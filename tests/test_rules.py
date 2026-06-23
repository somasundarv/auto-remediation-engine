from datetime import datetime, timezone

from auto_remediation_engine.alerts import Alert
from auto_remediation_engine.rules import Action, Rule


def _alert(service="checkout-service", alert_name="CheckoutHighErrorRate", severity="critical") -> Alert:
    return Alert(
        id="A1",
        timestamp=datetime(2026, 3, 4, 9, 10, tzinfo=timezone.utc),
        service=service,
        alert_name=alert_name,
        severity=severity,
    )


def test_wildcard_service_matches_any_service():
    rule = Rule(name="r", service="*", alert_pattern="StaleCache", action=Action(type="clear_cache"))
    assert rule.matches(_alert(service="anything", alert_name="StaleCacheDetected", severity="warning"))


def test_exact_service_mismatch_fails():
    rule = Rule(name="r", service="checkout-service", alert_pattern="HighErrorRate", action=Action(type="restart_pod"))
    assert not rule.matches(_alert(service="other-service"))


def test_severity_below_threshold_fails():
    rule = Rule(name="r", service="*", alert_pattern="HighErrorRate", min_severity="critical", action=Action(type="restart_pod"))
    assert not rule.matches(_alert(severity="warning"))


def test_pattern_match_is_case_insensitive():
    rule = Rule(name="r", service="*", alert_pattern="higherrorrate", action=Action(type="restart_pod"))
    assert rule.matches(_alert(alert_name="CheckoutHighErrorRate"))
