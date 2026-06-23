from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import yaml

SEVERITY_RANK = {"critical": 3, "warning": 2, "info": 1}


@dataclass
class Alert:
    id: str
    timestamp: datetime
    service: str
    alert_name: str
    severity: str
    summary: str = ""


def _parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def load_alerts(path: str | Path) -> list[Alert]:
    data = yaml.safe_load(Path(path).read_text())
    alerts = [
        Alert(
            id=a["id"],
            timestamp=_parse_ts(a["timestamp"]),
            service=a["service"],
            alert_name=a["alert_name"],
            severity=a.get("severity", "info"),
            summary=a.get("summary", ""),
        )
        for a in data.get("alerts", [])
    ]
    return sorted(alerts, key=lambda a: a.timestamp)
