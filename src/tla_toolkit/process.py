"""The result of one pinned-tool process run."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ProcessResult(BaseModel):
    """What one SANY or TLC run produced."""

    model_config = ConfigDict(extra="forbid")

    command: list[str]
    exit_code: int | None
    timed_out: bool = False
    duration_seconds: float
    stdout: str = ""
    stderr: str = ""
    states_found: int | None = None
    distinct_states: int | None = None
    action_counts: dict[str, int] = Field(default_factory=dict)
