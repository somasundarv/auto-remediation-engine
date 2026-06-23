from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .alerts import SEVERITY_RANK, Alert


@dataclass
class Action:
    type: str
    params: dict = field(default_factory=dict)


@dataclass
class Rule:
    name: str
    service: str  # exact service name, or "*" for any
    alert_pattern: str  # regex matched against alert.alert_name
    action: Action
    min_severity: str = "warning"
    cooldown_minutes: int = 15
    requires_approval: bool = False

    def matches(self, alert: Alert) -> bool:
        if self.service != "*" and self.service != alert.service:
            return False
        if not re.search(self.alert_pattern, alert.alert_name, re.IGNORECASE):
            return False
        if SEVERITY_RANK.get(alert.severity, 0) < SEVERITY_RANK.get(self.min_severity, 0):
            return False
        return True


def load_rules(path: str | Path) -> list[Rule]:
    data = yaml.safe_load(Path(path).read_text())
    rules = []
    for entry in data.get("rules", []):
        action_data = entry["action"]
        rules.append(
            Rule(
                name=entry["name"],
                service=entry.get("service", "*"),
                alert_pattern=entry["alert_pattern"],
                action=Action(type=action_data["type"], params=action_data.get("params", {})),
                min_severity=entry.get("min_severity", "warning"),
                cooldown_minutes=entry.get("cooldown_minutes", 15),
                requires_approval=entry.get("requires_approval", False),
            )
        )
    return rules


def find_matching_rule(alert: Alert, rules: list[Rule]) -> Rule | None:
    """First rule in the list whose conditions match the alert wins."""
    for rule in rules:
        if rule.matches(alert):
            return rule
    return None
