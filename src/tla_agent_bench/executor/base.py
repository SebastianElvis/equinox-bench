"""Executor types and the contract that every agent CLI implements."""

from __future__ import annotations

import json
import os
import subprocess
from abc import ABC, abstractmethod
from enum import StrEnum
from pathlib import Path
from typing import Any, ClassVar

from pydantic import Field

from ..models import StrictModel


class AgentKind(StrEnum):
    CODEX = "codex"
    CLAUDE = "claude"
    OPENCODE = "opencode"


class TokenEnforcement(StrEnum):
    UNRECORDED = "unrecorded"
    POST_HOC = "post_hoc"
    PER_INVOCATION = "per_invocation"


REASONING_EFFORTS = frozenset({"low", "medium", "high", "max"})

OFFICIAL_WALL_TIME_SECONDS = 5_400
# `docs/EVALUATION.md` names two token numbers. This one is the enforced safety
# ceiling that terminates a run. The 250,000-token accounting limit is scored
# after the run from the recorded total, which excludes cache reads.
OFFICIAL_TOKEN_LIMIT = 20_000_000
OFFICIAL_ACCOUNTING_TOKENS = 250_000
OFFICIAL_TOOL_CALL_LIMIT = 300
OFFICIAL_CPUS = 8
OFFICIAL_MEMORY_GB = 16

LIMIT_TERMINATIONS = frozenset(
    {"wall_time_limit", "token_limit", "tool_call_limit", "output_token_limit"}
)


class AgentLimits(StrictModel):
    wall_time_seconds: int = Field(default=OFFICIAL_WALL_TIME_SECONDS, ge=1)
    token_limit: int = Field(default=OFFICIAL_TOKEN_LIMIT, ge=1)
    tool_call_limit: int = Field(default=OFFICIAL_TOOL_CALL_LIMIT, ge=1)
    cpus: int = Field(default=OFFICIAL_CPUS, ge=1)
    memory_gb: int = Field(default=OFFICIAL_MEMORY_GB, ge=1)


def accounting_budget_compliant(
    *,
    duration_seconds: float,
    tokens_used: int,
    tool_calls: int,
    termination_reason: str,
    limits: AgentLimits,
) -> bool:
    """Apply the declared run limits and the official accounting limit."""

    return (
        duration_seconds <= limits.wall_time_seconds
        and tokens_used <= min(limits.token_limit, OFFICIAL_ACCOUNTING_TOKENS)
        and tool_calls <= limits.tool_call_limit
        and termination_reason not in LIMIT_TERMINATIONS
    )


class ExecutionRecord(StrictModel):
    """Observed facts about one supervised agent process.

    This record makes no benchmark claim. It reports what the agent did.
    """

    agent: AgentKind
    model: str
    reasoning_effort: str
    token_enforcement: TokenEnforcement
    started_at: str
    finished_at: str
    duration_seconds: float
    exit_code: int | None
    termination_reason: str
    tokens_used: int
    tool_calls: int
    usage_verified: bool
    agent_completed: bool
    budget_compliant: bool
    cli_version: str
    sandbox_profile: str

    @property
    def limit_termination(self) -> bool:
        """The supervisor stopped the agent at a declared budget."""

        return self.termination_reason in LIMIT_TERMINATIONS

    @property
    def normal_eligible(self) -> bool:
        """The agent exited on its own with verified usage."""

        return (
            self.exit_code == 0
            and self.agent_completed
            and self.usage_verified
            and self.termination_reason == "completed"
        )


class UsageTracker(ABC):
    """Read one agent CLI event stream into vendor-neutral usage counts."""

    def __init__(self, model: str) -> None:
        self.model = model
        self.tokens = 0
        self.tool_ids: set[str] = set()
        self.usage_verified = False
        self.completed = False
        self.failed = False
        #: True when the provider stopped one response at its output cap. The
        #: agent produced that response, so the attempt ends at a limit.
        self.output_limited = False

    @property
    def tool_calls(self) -> int:
        return len(self.tool_ids)

    def consume(self, line: str) -> None:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            return
        self.consume_event(event)

    @abstractmethod
    def consume_event(self, event: dict[str, Any]) -> None:
        """Apply one decoded stream event."""


class Executor(ABC):
    """One agent CLI at one model and one reasoning effort."""

    kind: ClassVar[AgentKind]
    binary: ClassVar[str]
    default_model: ClassVar[str]
    default_effort: ClassVar[str]
    # Optional environment override for the default effort. The explicit
    # argument always wins.
    effort_env: ClassVar[str | None] = None
    token_enforcement: ClassVar[TokenEnforcement]

    def __init__(self, *, model: str | None = None, effort: str | None = None) -> None:
        self.model = model or self.default_model
        if effort is None and self.effort_env:
            effort = os.environ.get(self.effort_env)
        self.effort = effort or self.default_effort
        if self.effort not in REASONING_EFFORTS:
            raise ValueError(
                f"{self.kind.value} reasoning effort must be one of "
                + ", ".join(sorted(REASONING_EFFORTS))
            )

    @abstractmethod
    def command(self, workspace: Path) -> list[str]:
        """Return the CLI argument list that runs one task in the workspace."""

    @abstractmethod
    def new_tracker(self) -> UsageTracker:
        """Return a fresh reader for this CLI's event stream."""

    def environment(self, workspace: Path) -> dict[str, str]:
        """Return environment values that isolate one agent CLI run."""

        del workspace
        return {}

    def cli_version(self) -> str:
        process = subprocess.run(
            [self.binary, "--version"],
            text=True,
            capture_output=True,
            timeout=15,
            check=False,
        )
        return (process.stdout or process.stderr).strip().splitlines()[0]
