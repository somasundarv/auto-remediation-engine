from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from .alerts import Alert
from .executor import Executor
from .rules import Rule, find_matching_rule


@dataclass
class AuditEntry:
    timestamp: datetime
    alert_id: str
    service: str
    rule_name: str | None
    action_type: str | None
    result: str  # executed | failed | skipped_cooldown | pending_approval | no_rule_matched
    detail: str


def run(alerts: list[Alert], rules: list[Rule], executor: Executor) -> list[AuditEntry]:
    last_run: dict[tuple[str, str], datetime] = {}
    entries: list[AuditEntry] = []

    for alert in alerts:
        rule = find_matching_rule(alert, rules)

        if rule is None:
            entries.append(
                AuditEntry(alert.timestamp, alert.id, alert.service, None, None, "no_rule_matched", "no rule matched this alert")
            )
            continue

        if rule.requires_approval:
            entries.append(
                AuditEntry(
                    alert.timestamp,
                    alert.id,
                    alert.service,
                    rule.name,
                    rule.action.type,
                    "pending_approval",
                    f"rule '{rule.name}' requires manual approval before {rule.action.type}",
                )
            )
            continue

        key = (alert.service, rule.name)
        last = last_run.get(key)
        if last is not None and alert.timestamp - last < timedelta(minutes=rule.cooldown_minutes):
            entries.append(
                AuditEntry(
                    alert.timestamp,
                    alert.id,
                    alert.service,
                    rule.name,
                    rule.action.type,
                    "skipped_cooldown",
                    f"rule '{rule.name}' fired within its {rule.cooldown_minutes}m cooldown",
                )
            )
            continue

        result = executor.execute(rule.action, alert.service)
        last_run[key] = alert.timestamp
        entries.append(
            AuditEntry(
                alert.timestamp,
                alert.id,
                alert.service,
                rule.name,
                rule.action.type,
                "executed" if result.success else "failed",
                result.detail,
            )
        )

    return entries
