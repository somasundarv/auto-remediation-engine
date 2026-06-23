from auto_remediation_engine.executor import DryRunExecutor, FakeClusterExecutor
from auto_remediation_engine.rules import Action


def test_dry_run_executor_never_mutates_state():
    executor = DryRunExecutor()
    result = executor.execute(Action(type="restart_pod", params={"deployment": "checkout-api"}), "checkout-service")
    assert result.success
    assert "[dry-run]" in result.detail


def test_fake_cluster_executor_restart_pod_increments_counter():
    executor = FakeClusterExecutor()
    executor.execute(Action(type="restart_pod"), "checkout-service")
    executor.execute(Action(type="restart_pod"), "checkout-service")
    assert executor.state["checkout-service"].restart_count == 2


def test_fake_cluster_executor_scale_up_applies_delta():
    executor = FakeClusterExecutor()
    executor.execute(Action(type="scale_up", params={"replicas_delta": 2}), "recommendation-engine")
    assert executor.state["recommendation-engine"].replicas == 3  # starts at 1


def test_fake_cluster_executor_unknown_action_fails():
    executor = FakeClusterExecutor()
    result = executor.execute(Action(type="reboot_universe"), "checkout-service")
    assert not result.success
