# auto-remediation-engine

![CI](https://github.com/somasundarv/auto-remediation-engine/actions/workflows/ci.yml/badge.svg)

Matches incoming alerts against a set of remediation rules and executes (or
simulates) the configured fix — restart a pod, scale up, clear a cache —
instead of just paging a human for the same known-pattern incident every
time. Built around the part that makes auto-remediation safe to actually run
in production: **cooldowns** (don't restart-loop a flapping service) and
**approval gating** (don't let a YAML rule auto-restart a database with no
human in the loop).

## How it works

1. **Rules** (`rules.py`) — each rule matches on service (exact name or `*`
   for any), a regex against the alert name, and a minimum severity. First
   matching rule in the list wins.
2. **Engine** (`engine.py`) — for each alert, in chronological order:
   - no rule matches → `no_rule_matched`
   - rule has `requires_approval: true` → `pending_approval`, **never
     executed automatically**, regardless of mode
   - rule fired on this `(service, rule)` pair within its `cooldown_minutes`
     window → `skipped_cooldown`
   - otherwise → execute the action, record `executed` or `failed`
3. **Executor** (`executor.py`) — pluggable.
   - `DryRunExecutor` (default): never mutates anything, just logs intent.
   - `FakeClusterExecutor`: simulates `restart_pod` / `scale_up` /
     `clear_cache` against in-memory per-service state. Stands in for a real
     `KubectlExecutor` so the matching/cooldown/approval logic is fully
     testable and demoable without touching real infrastructure or shelling
     out to anything.
4. **Audit log** — every alert produces one `AuditEntry`: what rule matched,
   what action was attempted, the result, and why.

## Usage

```bash
pip install -e .

# dry-run: report what would happen, mutate nothing
auto-remediation-engine --rules examples/rules.yaml --alerts examples/alerts.yaml --mode dry-run --format markdown

# apply: actually run the action against the simulated cluster state
auto-remediation-engine --rules examples/rules.yaml --alerts examples/alerts.yaml --mode apply --format markdown
```

### Example

`examples/alerts.yaml` has 5 alerts chosen to exercise every audit outcome:
a checkout-service error spike that fires twice 8 minutes apart (second one
hits the 15-minute cooldown), a recommendation-engine latency warning, a
critical billing-database alert gated behind `requires_approval`, and one
alert nothing matches.

**dry-run:**

```
| Time | Alert | Service | Rule | Action | Result | Detail |
|---|---|---|---|---|---|---|
| 09:10:00 | AL-1 | checkout-service | restart-checkout-on-high-errors | restart_pod | executed | [dry-run] would restart_pod on checkout-service with {'deployment': 'checkout-api'} |
| 09:18:00 | AL-2 | checkout-service | restart-checkout-on-high-errors | restart_pod | skipped_cooldown | rule 'restart-checkout-on-high-errors' fired within its 15m cooldown |
| 10:00:00 | AL-3 | recommendation-engine | scale-up-recommendation-on-latency | scale_up | executed | [dry-run] would scale_up on recommendation-engine with {'replicas_delta': 2} |
| 10:05:00 | AL-4 | billing-database | restart-database-requires-approval | restart_pod | pending_approval | rule 'restart-database-requires-approval' requires manual approval before restart_pod |
| 10:10:00 | AL-5 | user-profile-service | - | - | no_rule_matched | no rule matched this alert |
```

**apply** (same alerts, real-ish execution against `FakeClusterExecutor`):

```
| Time | Alert | Service | Rule | Action | Result | Detail |
|---|---|---|---|---|---|---|
| 09:10:00 | AL-1 | checkout-service | restart-checkout-on-high-errors | restart_pod | executed | restarted checkout-service (restart #1) |
| 09:18:00 | AL-2 | checkout-service | restart-checkout-on-high-errors | restart_pod | skipped_cooldown | rule 'restart-checkout-on-high-errors' fired within its 15m cooldown |
| 10:00:00 | AL-3 | recommendation-engine | scale-up-recommendation-on-latency | scale_up | executed | scaled recommendation-engine to 3 replicas |
| 10:05:00 | AL-4 | billing-database | restart-database-requires-approval | restart_pod | pending_approval | rule 'restart-database-requires-approval' requires manual approval before restart_pod |
| 10:10:00 | AL-5 | user-profile-service | - | - | no_rule_matched | no rule matched this alert |
```

Note `AL-4` is identical in both modes — approval-gated rules never execute,
dry-run or not.

## Rule format

```yaml
rules:
  - name: restart-checkout-on-high-errors
    service: checkout-service       # or "*" for any service
    alert_pattern: "HighErrorRate"  # regex against the alert name, case-insensitive
    min_severity: critical          # info | warning | critical
    action:
      type: restart_pod             # restart_pod | scale_up | clear_cache
      params:
        deployment: checkout-api
    cooldown_minutes: 15            # default 15
    requires_approval: false        # default false
```

## Development

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
```

12 tests, all offline — no network, no real infra, no API keys.

## Roadmap

- Real `KubectlExecutor` / `ShellExecutor` for actual cluster actions, behind
  an explicit opt-in flag (kept out of this version so cloning and running
  `--mode apply` can never touch real infrastructure by accident).
- Persist the audit log (SQLite) so cooldowns survive across process restarts
  instead of resetting each run.
- Webhook ingestion from Alertmanager/PagerDuty instead of a static batch file.

## License

MIT
