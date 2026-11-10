"""The OpenCode CLI executor."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .base import AgentKind, Executor, TokenEnforcement, UsageTracker


class OpenCodeUsageTracker(UsageTracker):
    def consume_event(self, event: dict[str, Any]) -> None:
        part = event.get("part")
        if not isinstance(part, dict):
            return
        if event.get("type") == "tool_use":
            identifier = part.get("callID") or part.get("id")
            self.tool_ids.add(str(identifier or f"tool-{len(self.tool_ids)}"))
            return
        if event.get("type") != "step_finish":
            return
        usage = part.get("tokens")
        if isinstance(usage, dict):
            cache = usage.get("cache")
            cache_write = cache.get("write", 0) if isinstance(cache, dict) else 0
            self.tokens += sum(
                int(value or 0)
                for value in (
                    usage.get("input", 0),
                    cache_write,
                    usage.get("output", 0),
                    usage.get("reasoning", 0),
                )
            )
            self.usage_verified = True
        reason = part.get("reason")
        if reason == "length":
            self.output_limited = True
        if reason not in {"stop", "tool-calls"}:
            self.failed = True
        elif reason == "stop":
            self.completed = True


class OpenCodeExecutor(Executor):
    kind = AgentKind.OPENCODE
    binary = "opencode"
    default_model = "zai-coding-plan/glm-5.3"
    default_effort = "high"
    token_enforcement = TokenEnforcement.PER_INVOCATION

    def command(self, workspace: Path) -> list[str]:
        return [
            "opencode",
            "run",
            "--pure",
            "--dangerously-skip-permissions",
            "--dir",
            str(workspace),
            "--model",
            self.model,
            "--variant",
            self.effort,
            "--agent",
            "build",
            "--title",
            "tlabench",
            "--format",
            "json",
        ]

    def environment(self, workspace: Path) -> dict[str, str]:
        allowed_shell = {
            "*": "deny",
            **{
                f"{command} *": "allow"
                for command in (
                    "java",
                    "tools/run-sany",
                    "tools/run-tlc",
                    "ls",
                    "find",
                    "rg",
                    "pwd",
                    "mkdir",
                    "test",
                    "chmod",
                    "head",
                    "tail",
                    "sed",
                    "wc",
                    "printf",
                    "cp",
                    "mv",
                    "shasum",
                    "javac",
                )
            },
        }
        config = {
            "$schema": "https://opencode.ai/config.json",
            "share": "disabled",
            "permission": {
                "bash": allowed_shell,
                "doom_loop": "allow",
                "external_directory": "deny",
                "question": "deny",
                "skill": "deny",
                "task": "deny",
                "webfetch": "deny",
                "websearch": "deny",
            },
        }
        return {
            "PWD": str(workspace),
            "XDG_CONFIG_HOME": str(workspace.parent / ".opencode-config"),
            "XDG_DATA_HOME": str(workspace.parent / ".opencode-data"),
            "XDG_STATE_HOME": str(workspace.parent / ".opencode-state"),
            "OPENCODE_CONFIG_CONTENT": json.dumps(
                config, sort_keys=True, separators=(",", ":")
            ),
            "OPENCODE_DISABLE_AUTOUPDATE": "1",
            "OPENCODE_DISABLE_CLAUDE_CODE": "1",
            "OPENCODE_DISABLE_DEFAULT_PLUGINS": "1",
            "OPENCODE_DISABLE_EXTERNAL_SKILLS": "1",
            "OPENCODE_DISABLE_LSP_DOWNLOAD": "1",
            "OPENCODE_DISABLE_PROJECT_CONFIG": "1",
            "OPENCODE_DISABLE_SHARE": "1",
            "OPENCODE_EXPERIMENTAL_OUTPUT_TOKEN_MAX": "131072",
        }

    def new_tracker(self) -> UsageTracker:
        return OpenCodeUsageTracker(self.model)
