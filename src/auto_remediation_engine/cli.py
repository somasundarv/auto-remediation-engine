from __future__ import annotations

from pathlib import Path

import click

from .alerts import load_alerts
from .engine import run
from .executor import DryRunExecutor, FakeClusterExecutor
from .report import render_markdown, render_table
from .rules import load_rules


@click.command()
@click.option("--rules", "rules_path", required=True, type=click.Path(exists=True), help="Remediation rules YAML.")
@click.option("--alerts", "alerts_path", required=True, type=click.Path(exists=True), help="Batch of alerts YAML.")
@click.option(
    "--mode",
    type=click.Choice(["dry-run", "apply"]),
    default="dry-run",
    show_default=True,
    help="dry-run only reports intent; apply executes against the in-memory simulated cluster.",
)
@click.option("--format", "fmt", type=click.Choice(["table", "markdown"]), default="table")
@click.option("--output", "output_path", type=click.Path(), default=None, help="Write markdown report to a file.")
def main(rules_path: str, alerts_path: str, mode: str, fmt: str, output_path: str | None) -> None:
    """Match alerts against remediation rules and execute (or simulate) the configured action."""
    rule_list = load_rules(rules_path)
    alert_list = load_alerts(alerts_path)
    executor = DryRunExecutor() if mode == "dry-run" else FakeClusterExecutor()

    entries = run(alert_list, rule_list, executor)

    if fmt == "table":
        render_table(entries)
    else:
        markdown = render_markdown(entries)
        if output_path:
            Path(output_path).write_text(markdown + "\n")
        else:
            click.echo(markdown)


if __name__ == "__main__":
    main()
