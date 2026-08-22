"""The scored evaluation must resume from whatever the result root holds.

These tests pin the two properties that make a stage range useful: a stage
skips work whose terminal record already exists, and a record that belongs to
a different planned_run is an error rather than a cache hit.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from pydantic import ValidationError

from tla_agent_bench.executor import OFFICIAL_ACCOUNTING_TOKENS, AgentKind
from tla_agent_bench.io import sha256_file
from tla_agent_bench.scored_profile import scored_profile_sha256
from tla_agent_bench.run.stages import (
    STAGE_ORDER,
    ScoredPlan,
    PlannedScoredRun,
    Stage,
    run_generate_stage,
    run_evaluation,
    plan_scored_evaluation,
    score_archived_run,
    run_score_stage,
    stage_range,
)

ROOT = Path(__file__).resolve().parents[1]


def _plan(seeds: tuple[int, ...] = (1, 2)) -> ScoredPlan:
    runs = [
        PlannedScoredRun(
            task_id="alpha",
            manifest_path="dataset/tasks/alpha/hidden-eval-data/manifest.yaml",
            agent=AgentKind.CLAUDE,
            model="claude-opus-5",
            reasoning_effort="high",
            run_seed=seed,
            run_id=f"alpha--claude--seed{seed}",
        )
        for seed in seeds
    ]
    return ScoredPlan(
        dataset_metadata_path="dataset/metadata.yaml",
        dataset_metadata_sha256=sha256_file(
            Path(__file__).resolve().parents[1] / "dataset/metadata.yaml"
        ),
        agent=AgentKind.CLAUDE,
        model="claude-opus-5",
        reasoning_effort="high",
        seeds=list(seeds),
        task_ids=["alpha"],
        runs=runs,
    )


def _write_record(root: Path, planned_run: PlannedScoredRun, **overrides: object) -> Path:
    directory = root / planned_run.run_id
    directory.mkdir(parents=True, exist_ok=True)
    payload = {
        "task_id": planned_run.task_id,
        "agent": planned_run.agent.value,
        "model": planned_run.model,
        "reasoning_effort": planned_run.reasoning_effort,
        "run_seed": planned_run.run_seed,
        "termination_reason": "completed",
        "exit_code": 0,
        "agent_completed": True,
        "usage_verified": True,
        "budget_compliant": True,
        **overrides,
    }
    path = directory / "run.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_the_task_root_is_the_package_and_not_the_hidden_data() -> None:
    """A canonical manifest sits one directory below the package root.

    The plan records `<package>/hidden-eval-data/manifest.yaml`, so taking the
    parent directory gives the hidden data. Every generate and score stage then
    validated the wrong directory and stopped with "hidden-eval-data/manifest
    .yaml is required" before it reached an agent.
    """

    from tla_agent_bench.run.stages import _task_root

    run = _plan().runs[0]
    assert _task_root(run).name == "alpha"
    assert (_task_root(run) / "hidden-eval-data" / "manifest.yaml").parts[
        -3:
    ] == ("alpha", "hidden-eval-data", "manifest.yaml")

    standalone = PlannedScoredRun(
        task_id="beta",
        manifest_path="dataset/tasks/beta/manifest.yaml",
        agent=AgentKind.CLAUDE,
        model="claude-opus-5",
        reasoning_effort="high",
        run_seed=1,
        run_id="beta--claude--seed1",
    )
    assert _task_root(standalone).name == "beta"


def test_stage_range_is_contiguous_and_ordered() -> None:
    assert stage_range(Stage.PLAN, Stage.REPORT) == STAGE_ORDER
    assert stage_range(Stage.SCORE, Stage.REPORT) == (Stage.SCORE, Stage.REPORT)
    assert stage_range(Stage.SCORE, Stage.SCORE) == (Stage.SCORE,)
    with pytest.raises(ValueError, match="runs before"):
        stage_range(Stage.REPORT, Stage.GENERATE)


# The scored planner takes a task whose properties hold and whose package
# carries a private behavior reference. The dataset decides the count, so
# this states the count the current dataset yields.
SCORED_TASK_COUNT = 115


def test_default_scored_plan_requires_private_reference_inputs() -> None:
    plan = plan_scored_evaluation(agent=AgentKind.CODEX, seeds=[1])

    assert len(plan.task_ids) == SCORED_TASK_COUNT
    assert plan.schema_version == "4.0"
    assert plan.reasoning_effort == "max"
    assert {run.reasoning_effort for run in plan.runs} == {"max"}
    for run in plan.runs:
        task_root = Path(run.manifest_path).parent.parent
        assert (
            task_root / "hidden-eval-data/source-adapter.yaml"
        ).is_file()
        assert (
            task_root / "hidden-eval-data/behavior.cfg"
        ).is_file()


def test_default_scored_plan_excludes_known_behavior_defects() -> None:
    plan = plan_scored_evaluation(agent=AgentKind.CODEX, seeds=[1])

    assert "bosco-one-step-core" not in plan.task_ids
    assert "linux-qspinlock" not in plan.task_ids


def test_prospective_plan_requires_behavior_suitability(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = yaml.safe_load((ROOT / "dataset/metadata.yaml").read_text())
    selected = "abstract-thread-barrier"
    for task in payload["tasks"]:
        task["properties"]["bounded_behavior_comparison"]["state"] = "unknown"
        if task["task_id"] == selected:
            task["properties"]["bounded_behavior_comparison"]["state"] = (
                "satisfied"
            )
    summary = payload["summary"]["bounded_behavior_comparison"]
    summary["satisfied"] = 1
    summary["not_satisfied"] = 0
    summary["unknown"] = len(payload["tasks"]) - 1
    metadata_path = tmp_path / "metadata.yaml"
    metadata_path.write_text(yaml.safe_dump(payload), encoding="utf-8")
    rootfs = "a" * 64
    runtime = "b" * 64
    profile = scored_profile_sha256()
    monkeypatch.setattr(
        "tla_agent_bench.run.stages._strict_evaluator_image_attestation",
        lambda records: (profile, rootfs, runtime),
    )
    plan = plan_scored_evaluation(
        metadata_path=metadata_path,
        agent=AgentKind.CODEX,
        seeds=[1],
        require_behavior_suitability=True,
    )

    assert plan.behavior_suitability_required
    assert plan.task_ids == [selected]
    assert plan.evaluator_profile_sha256 == profile
    assert plan.evaluator_rootfs_sha256 == rootfs
    assert plan.evaluator_runtime_sha256 == runtime


def test_run_evaluation_preserves_the_existing_task_set(tmp_path: Path) -> None:
    plan = plan_scored_evaluation(
        agent=AgentKind.CODEX,
        model="gpt-5.6-sol",
        effort="max",
        seeds=[1],
        task_ids=["abstract-thread-barrier"],
    )
    plan.dataset_metadata_path = "/another/checkout/dataset/metadata.yaml"
    result_root = tmp_path / "results"
    result_root.mkdir()
    plan_path = result_root / "plan.json"
    plan_path.write_text(
        plan.model_dump_json(indent=2) + "\n",
        encoding="utf-8",
    )
    original = plan_path.read_bytes()

    summary = run_evaluation(
        result_root=result_root,
        agent=AgentKind.CODEX,
        model="gpt-5.6-sol",
        effort="max",
        seeds=[1],
        start=Stage.PLAN,
        through=Stage.PLAN,
        preserve_existing_plan=True,
    )

    assert summary["run_count"] == 1
    assert plan_path.read_bytes() == original


def test_frozen_plan_must_match_the_requested_suitability_policy(
    tmp_path: Path,
) -> None:
    plan = plan_scored_evaluation(
        agent=AgentKind.CODEX,
        seeds=[1],
        task_ids=["abstract-thread-barrier"],
    )
    result_root = tmp_path / "results"
    result_root.mkdir()
    (result_root / "plan.json").write_text(
        plan.model_dump_json(indent=2) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="different behavior-suitability policy"):
        run_evaluation(
            result_root=result_root,
            agent=AgentKind.CODEX,
            seeds=[1],
            start=Stage.PLAN,
            through=Stage.PLAN,
            preserve_existing_plan=True,
            require_behavior_suitability=True,
        )


def test_prospective_plan_requires_the_scored_resource_profile(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError, match="scored resource profile"):
        run_evaluation(
            result_root=tmp_path / "results",
            agent=AgentKind.CODEX,
            seeds=[1],
            start=Stage.PLAN,
            through=Stage.PLAN,
            require_behavior_suitability=True,
            workers=1,
        )


@pytest.mark.parametrize(
    "binding",
    [
        {"evaluator_profile_sha256": "a" * 64},
        {"evaluator_rootfs_sha256": "b" * 64},
        {"evaluator_runtime_sha256": "c" * 64},
    ],
)
def test_plan_rejects_an_incomplete_evaluator_binding(
    binding: dict[str, str],
) -> None:
    with pytest.raises(ValidationError, match="must include"):
        ScoredPlan.model_validate(
            {
                **_plan().model_dump(mode="json"),
                **binding,
            }
        )


def test_bound_legacy_plan_enforces_the_scored_resource_profile(
    tmp_path: Path,
) -> None:
    plan = ScoredPlan.model_validate(
        {
            **_plan().model_dump(mode="json"),
            "behavior_suitability_required": False,
            "evaluator_profile_sha256": scored_profile_sha256(),
            "evaluator_rootfs_sha256": "b" * 64,
            "evaluator_runtime_sha256": "c" * 64,
            "task_ids": [],
            "runs": [],
        }
    )

    assert not plan.behavior_suitability_required
    with pytest.raises(ValueError, match="scored resource profile"):
        run_score_stage(plan, result_root=tmp_path, workers=1)


def test_bound_plan_rejects_a_different_evaluator_profile(
    tmp_path: Path,
) -> None:
    plan = ScoredPlan.model_validate(
        {
            **_plan().model_dump(mode="json"),
            "behavior_suitability_required": False,
            "evaluator_profile_sha256": "a" * 64,
            "evaluator_rootfs_sha256": "b" * 64,
            "evaluator_runtime_sha256": "c" * 64,
            "task_ids": [],
            "runs": [],
        }
    )

    with pytest.raises(ValueError, match="profile differs"):
        run_score_stage(plan, result_root=tmp_path)


def test_strict_score_stage_attests_image_code_and_rootfs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    code_digest = "b" * 64
    rootfs_digest = "c" * 64
    runtime_digest = "e" * 64
    plan = ScoredPlan.model_validate(
        {
            **_plan().model_dump(mode="json"),
            "behavior_suitability_required": True,
            "evaluator_profile_sha256": scored_profile_sha256(),
            "evaluator_rootfs_sha256": rootfs_digest,
            "evaluator_runtime_sha256": runtime_digest,
            "task_ids": [],
            "runs": [],
        }
    )
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.evaluator_code_sha256",
        lambda repository: code_digest,
    )
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.resolve_control_image",
        lambda image: (
            "image@sha256:" + "d" * 64,
            code_digest,
            rootfs_digest,
            runtime_digest,
        ),
    )

    outcome = run_score_stage(plan, result_root=tmp_path)

    assert outcome.ran == 0


def test_strict_score_stage_rejects_a_different_image_rootfs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plan = ScoredPlan.model_validate(
        {
            **_plan().model_dump(mode="json"),
            "behavior_suitability_required": True,
            "evaluator_profile_sha256": scored_profile_sha256(),
            "evaluator_rootfs_sha256": "c" * 64,
            "evaluator_runtime_sha256": "f" * 64,
            "task_ids": [],
            "runs": [],
        }
    )
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.evaluator_code_sha256",
        lambda repository: "b" * 64,
    )
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.resolve_control_image",
        lambda image: (
            "image@sha256:" + "d" * 64,
            "b" * 64,
            "e" * 64,
            "f" * 64,
        ),
    )

    with pytest.raises(ValueError, match="rootfs differs"):
        run_score_stage(plan, result_root=tmp_path)


def test_strict_score_stage_rejects_nonprofile_workers(tmp_path: Path) -> None:
    plan = ScoredPlan.model_validate(
        {
            **_plan().model_dump(mode="json"),
            "behavior_suitability_required": True,
            "evaluator_profile_sha256": scored_profile_sha256(),
            "evaluator_rootfs_sha256": "c" * 64,
            "evaluator_runtime_sha256": "d" * 64,
            "task_ids": [],
            "runs": [],
        }
    )

    with pytest.raises(ValueError, match="scored resource profile"):
        run_score_stage(plan, result_root=tmp_path, workers=1)


def test_strict_score_stage_rejects_a_different_image_runtime(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plan = ScoredPlan.model_validate(
        {
            **_plan().model_dump(mode="json"),
            "behavior_suitability_required": True,
            "evaluator_profile_sha256": scored_profile_sha256(),
            "evaluator_rootfs_sha256": "c" * 64,
            "evaluator_runtime_sha256": "d" * 64,
            "task_ids": [],
            "runs": [],
        }
    )
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.evaluator_code_sha256",
        lambda repository: "b" * 64,
    )
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.resolve_control_image",
        lambda image: (
            "image@sha256:" + "e" * 64,
            "b" * 64,
            "c" * 64,
            "f" * 64,
        ),
    )

    with pytest.raises(ValueError, match="runtime differs"):
        run_score_stage(plan, result_root=tmp_path)


def test_legacy_plan_file_omits_the_optional_policy_field(tmp_path: Path) -> None:
    result_root = tmp_path / "results"
    run_evaluation(
        result_root=result_root,
        agent=AgentKind.CODEX,
        seeds=[1],
        task_ids=["abstract-thread-barrier"],
        start=Stage.PLAN,
        through=Stage.PLAN,
    )

    payload = json.loads((result_root / "plan.json").read_text(encoding="utf-8"))
    assert "behavior_suitability_required" not in payload


def test_bound_legacy_plan_file_keeps_the_score_binding(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plan = ScoredPlan.model_validate(
        {
            **_plan().model_dump(mode="json"),
            "behavior_suitability_required": False,
            "evaluator_profile_sha256": scored_profile_sha256(),
            "evaluator_rootfs_sha256": "b" * 64,
            "evaluator_runtime_sha256": "c" * 64,
        }
    )
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.plan_scored_evaluation",
        lambda **kwargs: plan,
    )
    result_root = tmp_path / "results"

    run_evaluation(
        result_root=result_root,
        agent=AgentKind.CLAUDE,
        model="claude-opus-5",
        seeds=[1, 2],
        task_ids=["alpha"],
        start=Stage.PLAN,
        through=Stage.PLAN,
    )

    saved = ScoredPlan.model_validate_json(
        (result_root / "plan.json").read_text(encoding="utf-8")
    )
    assert not saved.behavior_suitability_required
    assert saved.evaluator_profile_sha256 == scored_profile_sha256()
    assert saved.evaluator_rootfs_sha256 == "b" * 64
    assert saved.evaluator_runtime_sha256 == "c" * 64


def test_run_evaluation_rejects_a_changed_dataset_digest(
    tmp_path: Path,
) -> None:
    plan = plan_scored_evaluation(
        agent=AgentKind.CODEX,
        model="gpt-5.6-sol",
        effort="max",
        seeds=[1],
        task_ids=["abstract-thread-barrier"],
    )
    plan.dataset_metadata_sha256 = "0" * 64
    result_root = tmp_path / "results"
    result_root.mkdir()
    (result_root / "plan.json").write_text(
        plan.model_dump_json(indent=2) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="current task contracts"):
        run_evaluation(
            result_root=result_root,
            agent=AgentKind.CODEX,
            model="gpt-5.6-sol",
            effort="max",
            seeds=[1],
            start=Stage.PLAN,
            through=Stage.PLAN,
            preserve_existing_plan=True,
        )


def test_no_write_plan_requires_a_frozen_or_narrow_plan(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError, match="requires"):
        run_evaluation(
            result_root=tmp_path / "results",
            agent=AgentKind.CODEX,
            model="gpt-5.6-sol",
            effort="max",
            seeds=[1],
            start=Stage.PLAN,
            through=Stage.PLAN,
            write_plan=False,
        )


def test_generate_skips_a_run_that_already_terminated(tmp_path: Path) -> None:
    plan = _plan()
    _write_record(tmp_path, plan.runs[0])
    called: list[int] = []

    def runner(*_args: object, run_seed: int = 1, **kwargs: object) -> object:
        assert kwargs["effort"] == "high"
        called.append(run_seed)
        _write_record(tmp_path, plan.runs[1])
        return object()

    outcome = run_generate_stage(
        plan,
        result_root=tmp_path,
        limits=None,  # type: ignore[arg-type]
        agent_runner=runner,
    )
    assert called == [2]
    assert (outcome.ran, outcome.reused) == (1, 1)


@pytest.mark.parametrize("recorded_effort", [None, "medium"])
def test_generate_refuses_a_missing_or_different_effort(
    tmp_path: Path, recorded_effort: str | None
) -> None:
    """A resume must not reuse a run with an unknown or different effort."""

    plan = _plan(seeds=(1,))
    overrides: dict[str, object] = {"reasoning_effort": recorded_effort}
    record_path = _write_record(tmp_path, plan.runs[0], **overrides)
    if recorded_effort is None:
        payload = json.loads(record_path.read_text(encoding="utf-8"))
        del payload["reasoning_effort"]
        record_path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="reasoning_effort"):
        run_generate_stage(
            plan,
            result_root=tmp_path,
            limits=None,  # type: ignore[arg-type]
            agent_runner=lambda *a, **k: pytest.fail("must not run"),
        )


@pytest.mark.parametrize("location", ["plan", "run"])
def test_plan_requires_reasoning_effort(location: str) -> None:
    payload = _plan(seeds=(1,)).model_dump()
    if location == "plan":
        del payload["reasoning_effort"]
    else:
        del payload["runs"][0]["reasoning_effort"]

    with pytest.raises(ValidationError, match="reasoning_effort"):
        ScoredPlan.model_validate(payload)


def test_plan_refuses_a_run_with_a_different_effort() -> None:
    payload = _plan(seeds=(1,)).model_dump()
    payload["runs"][0]["reasoning_effort"] = "medium"

    with pytest.raises(ValidationError, match="plan configuration"):
        ScoredPlan.model_validate(payload)


def test_generate_refuses_a_record_from_a_different_run(tmp_path: Path) -> None:
    """A changed plan must not silently adopt another run's record."""

    plan = _plan(seeds=(1,))
    _write_record(tmp_path, plan.runs[0], model="some-other-model")
    with pytest.raises(ValueError, match="does not match planned run"):
        run_generate_stage(
            plan,
            result_root=tmp_path,
            limits=None,  # type: ignore[arg-type]
            agent_runner=lambda *a, **k: pytest.fail("must not run"),
        )


def test_generate_refuses_a_record_that_never_terminated(tmp_path: Path) -> None:
    plan = _plan(seeds=(1,))
    path = _write_record(tmp_path, plan.runs[0])
    payload = json.loads(path.read_text())
    del payload["termination_reason"]
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError, match="not terminal"):
        run_generate_stage(
            plan,
            result_root=tmp_path,
            limits=None,  # type: ignore[arg-type]
            agent_runner=lambda *a, **k: pytest.fail("must not run"),
        )


def test_score_skips_records_that_already_carry_a_score(tmp_path: Path) -> None:
    plan = _plan(seeds=(1,))
    _write_record(tmp_path, plan.runs[0], score={"passed": True})
    outcome = run_score_stage(plan, result_root=tmp_path)
    assert (outcome.ran, outcome.reused, outcome.failed) == (0, 1, 0)


def test_score_refuses_a_record_with_a_different_effort(tmp_path: Path) -> None:
    plan = _plan(seeds=(1,))
    _write_record(
        tmp_path,
        plan.runs[0],
        reasoning_effort="medium",
        score={"passed": True},
    )

    with pytest.raises(ValueError, match="reasoning_effort"):
        run_score_stage(plan, result_root=tmp_path)


def test_score_counts_a_run_with_no_generated_record(tmp_path: Path) -> None:
    """Starting at the score stage must report gaps, not invent runs."""

    outcome = run_score_stage(_plan(seeds=(1,)), result_root=tmp_path)
    assert (outcome.ran, outcome.reused, outcome.failed) == (0, 0, 1)


def test_archived_score_records_the_resolved_evaluator_image(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    run = tmp_path / "run"
    submission = run / "workspace" / "submission"
    submission.mkdir(parents=True)
    record_path = run / "run.json"
    record_path.write_text(
        json.dumps(
            {
                "task_id": "alpha",
                "workspace": "workspace",
                "termination_reason": "completed",
                "exit_code": 0,
                "agent_completed": True,
                "usage_verified": True,
                "budget_compliant": True,
            }
        ),
        encoding="utf-8",
    )
    pinned = "tla-agent-bench:local@sha256:" + "a" * 64
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.validate_task_package",
        lambda task_root: SimpleNamespace(task_id="alpha"),
    )
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.validate_submission",
        lambda task_root, submission_root: None,
    )
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.resolve_evaluator_image",
        lambda image: pinned,
    )

    def fake_score(
        task_root: Path,
        submission_root: Path,
        *,
        image: str,
        workers: int,
        behavior_timeout_seconds: int,
    ) -> dict[str, object]:
        assert image == pinned
        assert behavior_timeout_seconds == 600
        return {
            "schema_version": "4.0",
            "task_id": "alpha",
            "task_digest": "sha256:" + "b" * 64,
            "submission_digest": "sha256:" + "c" * 64,
            "passed": True,
            "infrastructure_error": None,
            "checks": [],
            "metrics": {},
            "evaluator_version": "0.1.0",
        }

    monkeypatch.setattr(
        "tla_agent_bench.run.stages.score_in_docker", fake_score
    )

    result = score_archived_run(
        record_path,
        task_root=tmp_path / "task",
        evaluator_image="tla-agent-bench:local",
        workers=8,
        behavior_timeout_seconds=600,
    )

    assert result["evaluator_image"] == pinned
    assert json.loads(record_path.read_text(encoding="utf-8"))[
        "evaluator_image"
    ] == pinned


def test_archived_score_recomputes_accounting_budget(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    run = tmp_path / "run"
    submission = run / "workspace" / "submission"
    submission.mkdir(parents=True)
    record_path = run / "run.json"
    record_path.write_text(
        json.dumps(
            {
                "task_id": "alpha",
                "workspace": "workspace",
                "termination_reason": "completed",
                "exit_code": 0,
                "agent_completed": True,
                "usage_verified": True,
                "duration_seconds": 10,
                "tokens_used": OFFICIAL_ACCOUNTING_TOKENS + 1,
                "tool_calls": 2,
                "limits": {},
                "budget_compliant": True,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.validate_task_package",
        lambda task_root: SimpleNamespace(task_id="alpha"),
    )
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.validate_submission",
        lambda task_root, submission_root: None,
    )
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.resolve_evaluator_image",
        lambda image: image,
    )
    monkeypatch.setattr(
        "tla_agent_bench.run.stages.score_in_docker",
        lambda *args, **kwargs: {
            "passed": True,
            "infrastructure_error": None,
            "checks": [],
        },
    )

    result = score_archived_run(record_path, task_root=tmp_path / "task")

    assert result["eligible_for_official_score"] is True
    assert result["budget_compliant"] is False
    assert result["official_pass"] is False


def test_generate_discards_an_interrupted_run_directory(tmp_path: Path) -> None:
    """An interrupted run leaves no record, so resume must retry that planned_run.

    `workflow.open_run` refuses an existing directory. Without this the first
    interrupted planned_run stops every later resume of the same evaluation.
    """

    from tla_agent_bench.run.stages import _discard_partial_run

    partial = tmp_path / "task-claude-seed1"
    (partial / "workspace").mkdir(parents=True)
    _discard_partial_run(partial)
    assert not partial.exists()


def test_generate_refuses_to_discard_a_finished_run(tmp_path: Path) -> None:
    """A directory that holds a record names a paid run. Never remove it."""

    from tla_agent_bench.run.stages import _discard_partial_run

    finished = tmp_path / "task-claude-seed1"
    finished.mkdir(parents=True)
    (finished / "run.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="refusing to discard"):
        _discard_partial_run(finished)
    assert (finished / "run.json").is_file()
