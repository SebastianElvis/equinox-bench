from __future__ import annotations

import subprocess
from pathlib import Path

from tla_agent_bench.intake import PROMPT_READY_STATUSES, validate_intake_task
from tla_agent_bench.models import TaskSpec


ROOT = Path(__file__).resolve().parents[1]

PROVISIONAL_PRIVATE_TASKS = {
    "alpha-memory-load-store",
    "alpha-memory-barrier",
    "alpha-memory-llsc",
    "alpha-memory-llsc-barrier",
    "alpha-memory-full",
    "wildfire-cache-coherence",
}


def _task_manifests() -> list[Path]:
    paths = subprocess.check_output(
        ["git", "ls-files", "dataset/tasks/*/task.yaml"],
        cwd=ROOT,
        text=True,
    ).splitlines()
    selected = {ROOT / path for path in paths}
    selected.update(
        ROOT / "dataset" / "tasks" / task_id / "task.yaml"
        for task_id in PROVISIONAL_PRIVATE_TASKS
    )
    return sorted(selected)


def test_unified_task_corpus_is_prompt_ready_and_quota_accounted() -> None:
    manifests = _task_manifests()
    provisional: set[str] = set()

    for manifest in manifests:
        task, result = validate_intake_task(manifest)
        assert task.curator_status in PROMPT_READY_STATUSES
        assert result["prompt_verified"] is (
            task.curator_status == "prompt_ready"
        )
        if task.source_record.license.identifier == "license_pending_private_only":
            provisional.add(task.task_id)

    assert provisional == PROVISIONAL_PRIVATE_TASKS
    assert len(manifests) == 207


_TASK_ROOT_ALLOWED_FILES = {
    "task.yaml",
    "RATIONALE.md",
    "prompt.md",
    "interface.yaml",
    # A hand-authored TLA+ state-constraint module that this task's
    # analysis/semantic-validation/contract.yaml requires by name
    # (shared_scope_module); it is a check input, not regenerable
    # curator evidence output.
    "CCFRaftSemanticScope.tla",
}
_TASK_ROOT_ALLOWED_DIRS = {"upstream", "public", "analysis", "evaluator"}
_ANALYSIS_ROOT_ALLOWED_FILES = {"bounded-execution.yaml"}
_SEMANTIC_VALIDATION_ALLOWED_FILES = {"contract.yaml", "config.cfg", "identity.yaml"}


def test_task_package_root_has_no_files_outside_the_schema() -> None:
    unexpected: list[str] = []
    for task_dir in sorted((ROOT / "dataset" / "tasks").iterdir()):
        if not task_dir.is_dir():
            continue

        for entry in task_dir.iterdir():
            if entry.is_dir():
                if entry.name not in _TASK_ROOT_ALLOWED_DIRS:
                    unexpected.append(entry.relative_to(ROOT).as_posix())
            elif entry.name not in _TASK_ROOT_ALLOWED_FILES:
                unexpected.append(entry.relative_to(ROOT).as_posix())

        analysis_dir = task_dir / "analysis"
        if analysis_dir.is_dir():
            for entry in analysis_dir.iterdir():
                if entry.is_dir():
                    if entry.name != "semantic-validation":
                        unexpected.append(entry.relative_to(ROOT).as_posix())
                elif entry.name not in _ANALYSIS_ROOT_ALLOWED_FILES:
                    unexpected.append(entry.relative_to(ROOT).as_posix())

        semantic_validation_dir = analysis_dir / "semantic-validation"
        if semantic_validation_dir.is_dir():
            for entry in semantic_validation_dir.iterdir():
                if entry.name not in _SEMANTIC_VALIDATION_ALLOWED_FILES:
                    unexpected.append(entry.relative_to(ROOT).as_posix())

    assert unexpected == []


def test_task_suitability_has_no_legacy_boundary_or_registry() -> None:
    assert "rejected" not in TaskSpec.model_fields
    assert "rejection_reason" not in TaskSpec.model_fields

    stale: list[str] = []
    for path in sorted((ROOT / "dataset" / "tasks").rglob("*")):
        if (
            not path.is_file()
            or "upstream" in path.parts
            or path.suffix not in {".json", ".md", ".yaml", ".yml"}
        ):
            continue
        text = path.read_text(encoding="utf-8").lower()
        if "calibrat" in text or "registry/" in text:
            stale.append(path.relative_to(ROOT).as_posix())
        if path.name == "bounded-execution.yaml":
            payload = path.read_text(encoding="utf-8")
            if "semantic_score" in payload or "official_pass" in payload:
                stale.append(path.relative_to(ROOT).as_posix())

    assert stale == []
