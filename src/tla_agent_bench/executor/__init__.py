"""Supervised execution of an external coding-agent CLI.

An executor holds everything that changes when the benchmark runs a
different agent CLI or a different model: the command line, the stream
event format, the token accounting behavior, and the reasoning effort.
The supervision loop is the same for every executor.

To add an agent CLI, add one `Executor` subclass in this package and one
entry in `EXECUTORS`. Nothing outside this package changes.

The names below are the whole public interface. Import the submodules
directly only from this package or from its tests.
"""

from __future__ import annotations

from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from .base import (
    LIMIT_TERMINATIONS,
    OFFICIAL_ACCOUNTING_TOKENS,
    OFFICIAL_TOKEN_LIMIT,
    OFFICIAL_TOOL_CALL_LIMIT,
    OFFICIAL_WALL_TIME_SECONDS,
    REASONING_EFFORTS,
    AgentKind,
    AgentLimits,
    ExecutionRecord,
    Executor,
    TokenEnforcement,
    accounting_budget_compliant,
)
from .claude import ClaudeExecutor
from .codex import CodexExecutor
from .opencode import OpenCodeExecutor
from .supervisor import execute
from .workspace import QUICK_REFERENCE, REPOSITORY, stage_agent_workspace

EXECUTORS: Mapping[AgentKind, type[Executor]] = MappingProxyType(
    {
        AgentKind.CODEX: CodexExecutor,
        AgentKind.CLAUDE: ClaudeExecutor,
        AgentKind.OPENCODE: OpenCodeExecutor,
    }
)

DEFAULT_MODELS: Mapping[AgentKind, str] = MappingProxyType(
    {kind: executor.default_model for kind, executor in EXECUTORS.items()}
)


def get_executor(
    agent: AgentKind | str,
    *,
    model: str | None = None,
    effort: str | None = None,
) -> Executor:
    """Return the executor for one agent kind. Unknown kinds are an error."""

    try:
        executor = EXECUTORS[AgentKind(agent)]
    except (KeyError, ValueError) as exc:
        raise ValueError(f"unsupported agent: {agent}") from exc
    return executor(model=model, effort=effort)


def resolve_tool_jar(tool_jar: Path | None = None) -> Path:
    """Return the pinned TLA+ Tools JAR that the agent workspace receives."""

    jar = (tool_jar or REPOSITORY / "tools/tla2tools.jar").resolve()
    if not jar.is_file():
        raise FileNotFoundError(
            "tools/tla2tools.jar is missing; run scripts/fetch-tools"
        )
    return jar


__all__ = [
    "DEFAULT_MODELS",
    "LIMIT_TERMINATIONS",
    "OFFICIAL_ACCOUNTING_TOKENS",
    "QUICK_REFERENCE",
    "REPOSITORY",
    "OFFICIAL_TOKEN_LIMIT",
    "OFFICIAL_TOOL_CALL_LIMIT",
    "OFFICIAL_WALL_TIME_SECONDS",
    "REASONING_EFFORTS",
    "AgentKind",
    "AgentLimits",
    "ExecutionRecord",
    "Executor",
    "TokenEnforcement",
    "accounting_budget_compliant",
    "execute",
    "get_executor",
    "resolve_tool_jar",
    "stage_agent_workspace",
]
