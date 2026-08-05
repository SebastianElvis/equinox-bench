from __future__ import annotations

import subprocess
from pathlib import Path

from tla_agent_bench.intake import PROMPT_READY_STATUSES, validate_intake_task
from tla_agent_bench.io import load_model
from tla_agent_bench.models import TaskSpec
from tla_agent_bench.tla.behavior import extract_constant_config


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


def test_unified_task_dataset_is_prompt_ready_and_quota_accounted() -> None:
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


def test_agent_visible_prompts_exclude_private_source_material() -> None:
    exposed: list[str] = []
    stale_mode: list[str] = []
    for manifest_path in _task_manifests():
        task = load_model(manifest_path, TaskSpec)
        prompt_path = manifest_path.parent / task.prompt_path
        text = prompt_path.read_text(encoding="utf-8")
        lowered = text.casefold()
        if (
            "## source record" in lowered
            or "https://" in lowered
            or "http://" in lowered
            or "github.com" in lowered
            or "gitlab.com" in lowered
            or "bitbucket.com" in lowered
        ):
            exposed.append(task.task_id)
        if "tla+ or pluscal" in lowered or "genuine pluscal" in lowered:
            stale_mode.append(task.task_id)

    assert exposed == []
    assert stale_mode == []


_TASK_ROOT_ALLOWED_FILES = {
    "task.yaml",
    "RATIONALE.md",
    "prompt.md",
    "interface.yaml",
    # A hand-authored TLA+ state-constraint module that this task's
    # analysis/behavior-validation/contract.yaml requires by name
    # (shared_scope_module); it is a check input, not regenerable
    # curator evidence output.
    "CCFRaftBehaviorScope.tla",
}
#  holds the files a curator writes so a pinned source can run: a
# configuration when the source ships none, or a module that brings a name into
# scope that the source configuration overrides. They stay out of ,
# so the imported bytes remain exactly as the source published them.
_TASK_ROOT_ALLOWED_DIRS = {"upstream", "public", "analysis", "model"}
_ANALYSIS_ROOT_ALLOWED_FILES = {"bounded-execution.yaml"}
_BEHAVIOR_VALIDATION_ALLOWED_FILES = {"contract.yaml", "config.cfg"}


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
                    if entry.name != "behavior-validation":
                        unexpected.append(entry.relative_to(ROOT).as_posix())
                elif entry.name not in _ANALYSIS_ROOT_ALLOWED_FILES:
                    unexpected.append(entry.relative_to(ROOT).as_posix())

        behavior_validation_dir = analysis_dir / "behavior-validation"
        if behavior_validation_dir.is_dir():
            for entry in behavior_validation_dir.iterdir():
                if entry.name not in _BEHAVIOR_VALIDATION_ALLOWED_FILES:
                    unexpected.append(entry.relative_to(ROOT).as_posix())

    assert unexpected == []


def test_small_configuration_scope_matches_the_curated_finite_scope() -> None:
    """A declared small scope may only repeat the curated finite scope.

    The execution check runs a candidate under the small configuration. That
    scope comes from the finite config that the curator already validated in
    `analysis/behavior-validation/config.cfg`. A small configuration that
    widens, shrinks, or invents a bound would be an invented finite scope.
    """

    mismatched: list[str] = []
    for manifest_path in _task_manifests():
        task_root = manifest_path.parent
        task = load_model(manifest_path, TaskSpec)
        behavior_config = task_root / "analysis/behavior-validation/config.cfg"
        for configuration in task.configurations:
            if configuration.kind != "small":
                continue
            declared = task_root / configuration.config
            assert declared.is_file(), configuration.config
            if not behavior_config.is_file():
                # The evaluator reports an error on a package with no scoring
                # reference, so such a package has no scope to compare against.
                continue
            curated = extract_constant_config(
                behavior_config.read_text(encoding="utf-8")
            )
            promoted = extract_constant_config(
                declared.read_text(encoding="utf-8")
            )
            if promoted != curated:
                mismatched.append(f"{task.task_id}: {configuration.config}")

    assert mismatched == []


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
            if "behavior_score" in payload or "official_pass" in payload:
                stale.append(path.relative_to(ROOT).as_posix())

    assert stale == []
