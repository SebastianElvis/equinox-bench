from __future__ import annotations

import asyncio
import hashlib
import json
import tempfile
from pathlib import Path
from typing import Any

import yaml

from .agents import _prompt_text
from .executor import (
    OFFICIAL_TOKEN_LIMIT,
    OFFICIAL_TOOL_CALL_LIMIT,
    OFFICIAL_WALL_TIME_SECONDS,
)
from .models import SubmissionManifest
from .evaluator import redact_result, score_in_docker

SUBMISSION_ROOT = "/workspace/submission"
MAX_SUBMISSION_BYTES = 2_000_000


def _inspect_public_interface(task_root: Path) -> dict[str, Any]:
    """Return only fields an offline solver is allowed to observe."""

    manifest = yaml.safe_load(
        (task_root / "task.yaml").read_text(encoding="utf-8")
    )
    return {
        "schema_version": manifest["schema_version"],
        "prompt_version": manifest["prompt_version"],
        "constants": manifest["constants"],
        "observable": manifest["observable"],
        "configurations": manifest["configurations"],
        "allowed_modules": manifest["allowed_modules"],
        "has_liveness": manifest["has_liveness"],
        "has_fault_model": manifest["has_fault_model"],
        "multiphase": manifest["multiphase"],
    }


def _inspect_delivery_id(task_root: Path) -> str:
    """Use a stable opaque per-task label at the solver/scorer boundary."""

    manifest = yaml.safe_load(
        (task_root / "task.yaml").read_text(encoding="utf-8")
    )
    if manifest.get("split") != "private":
        return task_root.name
    digest = hashlib.sha256(
        f"tla-agent-bench-private-v1:{manifest['task_id']}".encode()
    ).hexdigest()
    return f"scored-{digest[:16]}"


def build_inspect_task(
    task_root: Path,
    *,
    solver: Any,
    evaluator_image: str = "tla-agent-bench:local",
    sandbox_config: str = "docker/inspect-compose.yaml",
) -> Any:
    """Create an Inspect Task without importing Inspect in the core package.

    `solver` may be an Inspect basic agent, Codex CLI bridge, Claude Code bridge,
    or another compatible Solver/Agent supplied by the experiment launcher.
    """
    try:
        from inspect_ai import Task
        from inspect_ai.dataset import Sample
        from inspect_ai.scorer import CORRECT, INCORRECT, Score, accuracy, scorer
        from inspect_ai.util import sandbox
    except ImportError as exc:
        raise RuntimeError("install the 'inspect' optional dependency") from exc

    public_files: dict[str, str] = {}
    for source in sorted((task_root / "public").rglob("*")):
        if source.is_file():
            relative = source.relative_to(task_root / "public").as_posix()
            public_files[f"/workspace/task/{relative}"] = source.read_text(encoding="utf-8")
    public_files["/workspace/task/interface.yaml"] = yaml.safe_dump(
        _inspect_public_interface(task_root),
        sort_keys=False,
        width=100,
    )
    quick_reference = Path(__file__).resolve().parents[2] / "docs/agent/TLA_QUICK_REFERENCE.md"
    if quick_reference.is_file():
        public_files["/workspace/docs/TLA_QUICK_REFERENCE.md"] = quick_reference.read_text(
            encoding="utf-8"
        )
    prompt = _prompt_text(task_root)
    prompt += (
        "\n\nWork offline. Write the final package under /workspace/submission. "
        "Do not stop after explaining it; create Solution.tla, Solution.cfg, "
        "submission.json, and any declared helper modules. You may use the local "
        "TLA+ toolchain and documentation. The generation budget is 90 minutes, "
        "20,000,000 tokens, and 300 tool calls."
    )

    @scorer(metrics=[accuracy()])
    def behavioral_scorer():
        async def score(state, target):
            del state, target
            try:
                raw_manifest = await sandbox().read_file(
                    f"{SUBMISSION_ROOT}/submission.json"
                )
                manifest = SubmissionManifest.model_validate_json(raw_manifest)
                names = {
                    "Solution.tla",
                    "submission.json",
                    *manifest.configurations,
                    *manifest.auxiliary_files,
                }
                with tempfile.TemporaryDirectory(prefix="tlabench-inspect-") as raw:
                    submission = Path(raw)
                    total = 0
                    for name in sorted(names):
                        content = await sandbox().read_file(f"{SUBMISSION_ROOT}/{name}")
                        encoded = content.encode("utf-8")
                        total += len(encoded)
                        if total > MAX_SUBMISSION_BYTES:
                            raise ValueError("submission exceeds 2 MB")
                        target_path = submission / name
                        target_path.parent.mkdir(parents=True, exist_ok=True)
                        target_path.write_bytes(encoded)
                    result = await asyncio.to_thread(
                        score_in_docker,
                        task_root,
                        submission,
                        image=evaluator_image,
                    )
                public = redact_result(result)
                public["task_id"] = delivery_id
                return Score(
                    value=CORRECT if result["passed"] else INCORRECT,
                    explanation=json.dumps(public, sort_keys=True),
                    metadata={"task_id": delivery_id, "passed": result["passed"]},
                )
            except Exception as exc:
                return Score(value=INCORRECT, explanation=f"Evaluation failed: {exc}")

        return score

    delivery_id = _inspect_delivery_id(task_root)
    sample = Sample(
        id=delivery_id,
        input=prompt,
        target="behaviorally faithful TLA+ package",
        files=public_files,
        metadata={"offline": True},
        sandbox=("docker", sandbox_config),
    )
    return Task(
        dataset=[sample],
        solver=solver,
        scorer=behavioral_scorer(),
        token_limit=OFFICIAL_TOKEN_LIMIT,
        time_limit=OFFICIAL_WALL_TIME_SECONDS,
        message_limit=OFFICIAL_TOOL_CALL_LIMIT,
        fail_on_error=False,
        metadata={
            "tool_call_limit": OFFICIAL_TOOL_CALL_LIMIT,
            "cpus": 8,
            "memory_gb": 16,
            "network": "none",
            "evaluator_image": evaluator_image,
        },
        name=f"tla_agent_bench_{delivery_id.replace('-', '_')}",
        version="1.0",
    )
