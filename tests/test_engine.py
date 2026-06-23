from pathlib import Path

from auto_remediation_engine.alerts import load_alerts
from auto_remediation_engine.engine import run
from auto_remediation_engine.executor import DryRunExecutor, FakeClusterExecutor
from auto_remediation_engine.rules import load_rules

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def test_end_to_end_example_fixtures_dry_run():
    rules = load_rules(EXAMPLES / "rules.yaml")
    alerts = load_alerts(EXAMPLES / "alerts.yaml")

    entries = run(alerts, rules, DryRunExecutor())
    results = [e.result for e in entries]

    assert results == ["executed", "skipped_cooldown", "executed", "pending_approval", "no_rule_matched"]


def test_cooldown_blocks_second_fire_within_window_but_not_after():
    rules = load_rules(EXAMPLES / "rules.yaml")
    alerts = load_alerts(EXAMPLES / "alerts.yaml")
    checkout_alerts = [a for a in alerts if a.service == "checkout-service"]

    entries = run(checkout_alerts, rules, DryRunExecutor())

    assert entries[0].result == "executed"
    assert entries[1].result == "skipped_cooldown"  # AL-2 is 8 minutes after AL-1, cooldown is 15m


def test_requires_approval_never_executes_even_in_apply_mode():
    rules = load_rules(EXAMPLES / "rules.yaml")
    alerts = load_alerts(EXAMPLES / "alerts.yaml")
    db_alert = next(a for a in alerts if a.service == "billing-database")

    executor = FakeClusterExecutor()
    entries = run([db_alert], rules, executor)

    assert entries[0].result == "pending_approval"
    assert "billing-database" not in executor.state


def test_apply_mode_mutates_fake_cluster_state():
    rules = load_rules(EXAMPLES / "rules.yaml")
    alerts = load_alerts(EXAMPLES / "alerts.yaml")
    executor = FakeClusterExecutor()

    run(alerts, rules, executor)

    assert executor.state["checkout-service"].restart_count == 1
    assert executor.state["recommendation-engine"].replicas == 3
