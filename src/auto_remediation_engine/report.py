from __future__ import annotations

from rich.console import Console
from rich.table import Table

from .engine import AuditEntry

_RESULT_STYLE = {
    "executed": "green",
    "failed": "red",
    "skipped_cooldown": "yellow",
    "pending_approval": "yellow",
    "no_rule_matched": "white",
}


def render_table(entries: list[AuditEntry]) -> None:
    table = Table(title="Remediation Audit Log")
    table.add_column("Time")
    table.add_column("Alert")
    table.add_column("Service")
    table.add_column("Rule")
    table.add_column("Action")
    table.add_column("Result")
    table.add_column("Detail")

    for e in entries:
        style = _RESULT_STYLE.get(e.result, "white")
        table.add_row(
            e.timestamp.strftime("%H:%M:%S"),
            e.alert_id,
            e.service,
            e.rule_name or "-",
            e.action_type or "-",
            f"[{style}]{e.result}[/{style}]",
            e.detail,
        )
    Console().print(table)


def render_markdown(entries: list[AuditEntry]) -> str:
    lines = ["| Time | Alert | Service | Rule | Action | Result | Detail |", "|---|---|---|---|---|---|---|"]
    for e in entries:
        lines.append(
            f"| {e.timestamp.strftime('%H:%M:%S')} | {e.alert_id} | {e.service} | {e.rule_name or '-'} "
            f"| {e.action_type or '-'} | {e.result} | {e.detail} |"
        )
    return "\n".join(lines)
