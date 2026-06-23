from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .rules import Action


@dataclass
class ExecutionResult:
    success: bool
    detail: str


class Executor(Protocol):
    mode: str

    def execute(self, action: Action, service: str) -> ExecutionResult: ...


class DryRunExecutor:
    """Default executor. Never mutates state, just reports what *would* happen."""

    mode = "dry-run"

    def execute(self, action: Action, service: str) -> ExecutionResult:
        return ExecutionResult(
            success=True, detail=f"[dry-run] would {action.type} on {service} with {action.params}"
        )


@dataclass
class ServiceState:
    replicas: int = 1
    restart_count: int = 0
    cache_clears: int = 0


class FakeClusterExecutor:
    """Simulates remediation against an in-memory cluster state.

    Stands in for a real KubectlExecutor/ShellExecutor so the engine's
    matching/cooldown/approval logic can be demoed and tested end-to-end
    without touching real infrastructure or shelling out to anything.
    """

    mode = "apply"

    def __init__(self) -> None:
        self.state: dict[str, ServiceState] = {}

    def _state_for(self, service: str) -> ServiceState:
        return self.state.setdefault(service, ServiceState())

    def execute(self, action: Action, service: str) -> ExecutionResult:
        state = self._state_for(service)
        if action.type == "restart_pod":
            state.restart_count += 1
            return ExecutionResult(True, f"restarted {service} (restart #{state.restart_count})")
        if action.type == "scale_up":
            delta = action.params.get("replicas_delta", 1)
            state.replicas += delta
            return ExecutionResult(True, f"scaled {service} to {state.replicas} replicas")
        if action.type == "clear_cache":
            state.cache_clears += 1
            return ExecutionResult(True, f"cleared cache for {service} (clear #{state.cache_clears})")
        return ExecutionResult(False, f"unknown action type '{action.type}'")
