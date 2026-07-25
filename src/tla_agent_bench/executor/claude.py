"""The Claude Code CLI executor."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .base import AgentKind, Executor, TokenEnforcement, UsageTracker


class ClaudeUsageTracker(UsageTracker):
    def consume_event(self, event: dict[str, Any]) -> None:
        message = event.get("message")
        if isinstance(message, dict):
            usage = message.get("usage")
            if isinstance(usage, dict):
                total = sum(
                    int(usage.get(field, 0) or 0)
                    for field in (
                        "input_tokens",
                        "cache_creation_input_tokens",
                        "cache_read_input_tokens",
                        "output_tokens",
                    )
                )
                # Claude emits one assistant event per model invocation. These
                # usage objects are per invocation, whereas the final
                # modelUsage object is aggregate. Summing here makes the live
                # budget supervisor enforce the same accounting as the final
                # authoritative total.
                self.tokens += total
            for block in message.get("content", []):
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    self.tool_ids.add(str(block.get("id")))
        if event.get("type") == "result":
            self.completed = not bool(event.get("is_error", False))
            self.failed = not self.completed
            model_usage = event.get("modelUsage", {}).get(self.model, {})
            if model_usage:
                self.tokens = sum(
                    int(model_usage.get(field, 0) or 0)
                    for field in (
                        "inputTokens",
                        "cacheCreationInputTokens",
                        "cacheReadInputTokens",
                        "outputTokens",
                    )
                )
                self.usage_verified = True
            else:
                usage = event.get("usage", {})
                self.tokens = max(
                    self.tokens,
                    sum(
                        int(usage.get(field, 0) or 0)
                        for field in (
                            "input_tokens",
                            "cache_creation_input_tokens",
                            "cache_read_input_tokens",
                            "output_tokens",
                        )
                    ),
                )
                self.usage_verified = bool(usage)


class ClaudeExecutor(Executor):
    kind = AgentKind.CLAUDE
    binary = "claude"
    default_model = "claude-fable-5"
    default_effort = "high"
    effort_env = "TLABENCH_CLAUDE_EFFORT"
    # Claude emits usage after each model invocation, so its supervisor can
    # stop between invocations but cannot interrupt one invocation.
    token_enforcement = TokenEnforcement.PER_INVOCATION

    def command(self, workspace: Path) -> list[str]:
        del workspace
        return [
            "claude",
            "-p",
            "--model",
            self.model,
            "--effort",
            self.effort,
            "--output-format",
            "stream-json",
            "--verbose",
            "--no-session-persistence",
            "--safe-mode",
            "--permission-mode",
            "dontAsk",
            "--tools",
            "Read,Write,Edit,Bash",
            "--allowedTools",
            "Read",
            "Write",
            "Edit",
            "Bash(java *)",
            "Bash(../tools/run-*)",
            "Bash(tools/run-*)",
            "Bash(ls *)",
            "Bash(find *)",
            "Bash(rg *)",
            "Bash(pwd)",
            "Bash(mkdir *)",
            "Bash(test *)",
            "Bash(chmod *)",
            "Bash(head *)",
            "Bash(tail *)",
            "Bash(sed *)",
            "Bash(wc *)",
            "Bash(printf *)",
            "Bash(cp *)",
            "Bash(mv *)",
            "Bash(shasum *)",
            "Bash(javac *)",
            "--disallowedTools",
            "WebSearch",
            "WebFetch",
        ]

    def new_tracker(self) -> UsageTracker:
        return ClaudeUsageTracker(self.model)
