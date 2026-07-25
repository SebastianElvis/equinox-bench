"""The Codex CLI executor."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .base import AgentKind, Executor, TokenEnforcement, UsageTracker


class CodexUsageTracker(UsageTracker):
    def consume_event(self, event: dict[str, Any]) -> None:
        usage = event.get("usage")
        if event.get("type") == "turn.completed" and isinstance(usage, dict):
            self.tokens = max(
                self.tokens,
                sum(
                    int(usage.get(field, 0) or 0)
                    for field in (
                        "input_tokens",
                        "cached_input_tokens",
                        "output_tokens",
                        "reasoning_output_tokens",
                    )
                ),
            )
            self.usage_verified = True
            self.completed = True
        elif event.get("type") == "turn.failed":
            self.failed = True
        item = event.get("item")
        if isinstance(item, dict) and event.get("type") in {"item.started", "item.completed"}:
            item_type = str(item.get("type", ""))
            if item_type in {
                "command_execution",
                "file_change",
                "mcp_tool_call",
                "web_search",
                "tool_call",
                "todo_list",
            }:
                self.tool_ids.add(str(item.get("id") or f"{item_type}-{len(self.tool_ids)}"))


class CodexExecutor(Executor):
    kind = AgentKind.CODEX
    binary = "codex"
    default_model = "gpt-5.6-sol"
    default_effort = "max"
    # Codex emits authoritative usage only with the terminal turn.completed
    # event. Its supervisor cannot observe usage before the turn ends.
    token_enforcement = TokenEnforcement.POST_HOC

    def command(self, workspace: Path) -> list[str]:
        return [
            "codex",
            "--ask-for-approval",
            "never",
            "exec",
            "--ephemeral",
            "--ignore-user-config",
            "--ignore-rules",
            "--skip-git-repo-check",
            # The entire CLI process and every child it launches are already
            # inside the benchmark's outer Seatbelt profile. Avoid Codex's
            # nested macOS sandbox here: it canonicalizes /var and
            # /private/var differently for mkdtemp workspaces and can make the
            # anonymous workspace spuriously read-only. This flag is intended
            # for automation that supplies an external sandbox.
            "--dangerously-bypass-approvals-and-sandbox",
            "-c",
            f'model_reasoning_effort="{self.effort}"',
            "-c",
            "model_context_window=250000",
            "-m",
            self.model,
            "--json",
            "-C",
            str(workspace),
            "-",
        ]

    def new_tracker(self) -> UsageTracker:
        return CodexUsageTracker(self.model)
