from __future__ import annotations

import json
from pathlib import Path

import pytest

from tla_agent_bench.agents import (
    AgentKind,
    AgentLimits,
    DockerResourceAttestation,
    TokenEnforcement,
)
from tla_agent_bench.task_agents import TaskAgentRunResult
from tla_agent_bench.models import DatasetPropertyState
from tla_agent_bench.task_batch import (
    EvaluatorName,
    REPOSITORY,
    evaluator_profile,
    execute_task_batch,
    parse_property_requirements,
    parse_seeds,
    plan_task_batch,
)
from tla_agent_bench.task_properties import PropertyName
from tla_agent_bench.cli import _parser


def _result(task_id: str, agent: AgentKind, model: str, seed: int) -> TaskAgentRunResult:
    return TaskAgentRunResult(
        run_id=f"{task_id}-{agent.value}-seed{seed}-task",
        task_id=task_id,
        agent=agent,
        model=model,
        run_seed=seed,
        started_at="2026-07-21T00:00:00+00:00",
        finished_at="2026-07-21T00:00:01+00:00",
        duration_seconds=1.0,
        exit_code=1,
        termination_reason="agent_error",
        tokens_used=0,
        token_enforcement=TokenEnforcement.UNRECORDED,
        tool_calls=0,
        usage_verified=False,
        agent_completed=False,
        budget_compliant=True,
        trajectory="trajectory.jsonl",
        stderr_log="stderr.log",
        workspace="workspace",
        limits=AgentLimits(),
        docker_resources=DockerResourceAttestation(
            requested_cpus=8,
            requested_memory_bytes=16 * 1024**3,
            effective_cpus=8,
            effective_memory_bytes=16 * 1024**3,
            sufficient=True,
        ),
        cli_version="fake",
        sandbox_profile="fake",
    )


def _write_terminal(result_root: Path, result: TaskAgentRunResult) -> Path:
    destination = result_root / result.run_id
    destination.mkdir(parents=True)
    path = destination / "run.json"
    path.write_text(
        json.dumps(result.model_dump(mode="json"), indent=2) + "\n",
        encoding="utf-8",
    )
    return path


def test_simple_plan_defaults_to_all_manifest_tasks(
    tmp_path: Path,
) -> None:
    plan = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CODEX,
        seeds=[1, 3],
        limit=2,
    )

    assert plan.registry_task_count == 207
    assert plan.evaluator is EvaluatorName.SIMPLE
    assert plan.selection_policy == "property_filter"
    assert plan.property_requirements == {}
    assert plan.selected_task_count == 2
    assert plan.slot_count == 4
    assert [slot.run_seed for slot in plan.slots] == [1, 3, 1, 3]
    assert plan.official_pass is None
    assert plan.semantic_score is None
    assert all(slot.official_pass is None for slot in plan.slots)


def test_simple_plan_selects_all_tasks_without_semantic_sidecars(
    tmp_path: Path,
) -> None:
    plan = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CODEX,
    )

    assert plan.registry_task_count == 207
    assert plan.selected_task_count == 207
    assert plan.slot_count == 207
    assert len({slot.task_id for slot in plan.slots}) == 207
    assert all(not slot.semantic_requested for slot in plan.slots)
    assert all(slot.evaluator is EvaluatorName.SIMPLE for slot in plan.slots)


def test_semantic_plan_uses_a_property_selected_task_set(
    tmp_path: Path,
) -> None:
    plan = plan_task_batch(
        property_requirements={
            PropertyName.SEMANTIC_VALIDATION:
                DatasetPropertyState.SATISFIED,
        },
        result_root=tmp_path,
        agent=AgentKind.CODEX,
        semantic=True,
    )

    assert plan.selection_policy == "property_filter"
    assert plan.evaluator is EvaluatorName.SEMANTIC
    assert plan.property_requirements == {
        PropertyName.SEMANTIC_VALIDATION:
            DatasetPropertyState.SATISFIED,
    }
    assert plan.selected_task_count > 0
    assert plan.selected_task_count == len(plan.slots)
    assert all(slot.semantic_requested for slot in plan.slots)


def test_named_evaluator_and_legacy_semantic_api_resolve_identically(
    tmp_path: Path,
) -> None:
    named = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CODEX,
        evaluator="semantic",
        limit=2,
    )
    legacy = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CODEX,
        semantic=True,
        limit=2,
    )

    assert named.evaluator is EvaluatorName.SEMANTIC
    assert [slot.task_id for slot in named.slots] == [
        slot.task_id for slot in legacy.slots
    ]
    with pytest.raises(ValueError, match="conflicts"):
        evaluator_profile("semantic", semantic=False)


def test_deterministic_shards_are_disjoint_and_cover_filtered_tasks(
    tmp_path: Path,
) -> None:
    whole = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CODEX,
        limit=11,
    )
    shards = [
        plan_task_batch(
            result_root=tmp_path,
            agent=AgentKind.CODEX,
            limit=11,
            shard_count=3,
            shard_index=index,
        )
        for index in range(3)
    ]

    whole_ids = [slot.task_id for slot in whole.slots]
    shard_ids = [[slot.task_id for slot in plan.slots] for plan in shards]
    assert shard_ids == [whole_ids[0::3], whole_ids[1::3], whole_ids[2::3]]
    assert set().union(*(set(ids) for ids in shard_ids)) == set(whole_ids)
    assert sum(len(ids) for ids in shard_ids) == len(whole_ids)
    assert all(plan.unsharded_selected_task_count == 11 for plan in shards)


@pytest.mark.parametrize(
    ("shard_count", "shard_index", "message"),
    [(0, 0, "positive"), (2, -1, "zero-based"), (2, 2, "zero-based")],
)
def test_plan_rejects_invalid_shards(
    tmp_path: Path,
    shard_count: int,
    shard_index: int,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        plan_task_batch(
            result_root=tmp_path,
            agent=AgentKind.CODEX,
            shard_count=shard_count,
            shard_index=shard_index,
        )


def test_plan_task_filter_uses_benchmark_order_and_semantic_rejects_unmapped(
    tmp_path: Path,
) -> None:
    plan = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CLAUDE,
        task_ids=[
            "auxiliary-variable-lock",
            "aiorwlock-current-production",
        ],
    )
    assert [slot.task_id for slot in plan.slots] == [
        "aiorwlock-current-production",
        "auxiliary-variable-lock",
    ]

    simple = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CLAUDE,
        task_ids=["standard-raft"],
    )
    assert [slot.task_id for slot in simple.slots] == ["standard-raft"]

    with pytest.raises(ValueError, match="lack required evaluator files"):
        plan_task_batch(
            result_root=tmp_path,
            agent=AgentKind.CLAUDE,
            task_ids=["standard-raft"],
            semantic=True,
        )


def test_plan_skips_only_matching_terminal_run_records(tmp_path: Path) -> None:
    result = _result(
        "aiorwlock-current-production",
        AgentKind.CODEX,
        "gpt-5.6-sol",
        1,
    )
    _write_terminal(tmp_path, result)

    plan = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CODEX,
        task_ids=["aiorwlock-current-production"],
    )
    assert plan.slots[0].terminal_run_exists is True

    payload = json.loads(
        Path(plan.slots[0].result_path).read_text(encoding="utf-8")
    )
    payload["model"] = "a-different-model"
    Path(plan.slots[0].result_path).write_text(
        json.dumps(payload),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="does not match slot"):
        plan_task_batch(
            result_root=tmp_path,
            agent=AgentKind.CODEX,
            task_ids=["aiorwlock-current-production"],
        )


def test_plan_rejects_semantic_sidecar_that_claims_a_score(
    tmp_path: Path,
) -> None:
    run_id = "aiorwlock-current-production-codex-seed1-task"
    destination = tmp_path / run_id
    destination.mkdir(parents=True)
    (destination / "semantic-small.json").write_text(
        json.dumps({"semantic_pass": True, "semantic_score": 1.0}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="claims a benchmark score"):
        plan_task_batch(
            result_root=tmp_path,
            agent=AgentKind.CODEX,
            task_ids=["aiorwlock-current-production"],
            semantic=True,
        )


def test_execute_is_sequential_and_preserves_null_scores(tmp_path: Path) -> None:
    plan = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CODEX,
        seeds=[2],
        limit=2,
    )
    calls: list[str] = []

    def fake_agent(
        manifest: Path,
        result_root: Path,
        **kwargs: object,
    ) -> TaskAgentRunResult:
        task_id = manifest.parent.name
        calls.append(task_id)
        result = _result(
            task_id,
            kwargs["agent"],  # type: ignore[arg-type]
            str(kwargs["model"]),
            int(kwargs["run_seed"]),  # type: ignore[arg-type]
        )
        _write_terminal(result_root, result)
        return result

    execution = execute_task_batch(
        plan,
        result_root=tmp_path,
        limits=AgentLimits(),
        diagnostic_timeout_seconds=30,
        agent_runner=fake_agent,
    )

    assert calls == [slot.task_id for slot in plan.slots]
    assert execution.completed_count == 2
    assert execution.orchestration_error_count == 0
    assert execution.official_pass is None
    assert execution.semantic_score is None
    assert all(outcome.official_pass is None for outcome in execution.outcomes)
    assert all(
        outcome.eligible_for_official_score is False
        for outcome in execution.outcomes
    )


def test_execute_resumes_terminal_slot_and_runs_missing_semantic_sidecar(
    tmp_path: Path,
) -> None:
    result = _result(
        "aiorwlock-current-production",
        AgentKind.CLAUDE,
        "claude-fable-5",
        1,
    )
    _write_terminal(tmp_path, result)
    candidate = tmp_path / result.run_id / "workspace/submission"
    candidate.mkdir(parents=True)
    (candidate / "Solution.tla").write_text(
        "---- MODULE Solution ----\n====\n",
        encoding="utf-8",
    )
    plan = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CLAUDE,
        task_ids=["aiorwlock-current-production"],
        semantic=True,
    )
    semantic_calls: list[str] = []

    def fail_agent(*args: object, **kwargs: object) -> TaskAgentRunResult:
        raise AssertionError("terminal agent slot must not be relaunched")

    def fake_semantic(**kwargs: object) -> dict[str, object]:
        semantic_calls.append(kwargs["slot"].run_id)  # type: ignore[union-attr]
        output = kwargs["output"]
        assert isinstance(output, Path)
        payload = {
            "semantic_pass": False,
            "official_pass": None,
            "semantic_score": None,
        }
        output.write_text(json.dumps(payload), encoding="utf-8")
        return payload

    execution = execute_task_batch(
        plan,
        result_root=tmp_path,
        limits=AgentLimits(),
        diagnostic_timeout_seconds=30,
        agent_runner=fail_agent,
        semantic_runner=fake_semantic,
    )

    assert execution.skipped_terminal_count == 1
    assert semantic_calls == [result.run_id]
    assert execution.outcomes[0].semantic_score is None


def test_seed_parser_and_cli_dry_run_surface() -> None:
    assert parse_seeds("1,3,3,5") == [1, 3, 5]
    with pytest.raises(ValueError, match="positive"):
        parse_seeds("0")

    args = _parser().parse_args(
        [
            "run-task-batch",
            "--agent",
            "codex",
            "--seeds",
            "1,2",
            "--limit",
            "3",
            "--task-id",
            "aiorwlock-current-production",
            "--require",
            "source_provenance=satisfied",
            "--dry-run",
            "--semantic",
        ]
    )
    assert args.command == "run-task-batch"
    assert args.registry == REPOSITORY / "registry/task-properties.yaml"
    assert args.require == ["source_provenance=satisfied"]
    assert args.dry_run is True
    assert args.semantic is True
    assert args.evaluator == "simple"
    assert args.shard_count == 1
    assert args.shard_index == 0
    assert args.wall_time_seconds == 5_400
    assert args.token_limit == 20_000_000
    assert args.tool_call_limit == 300

    named = _parser().parse_args(
        [
            "run-task-batch",
            "--agent",
            "codex",
            "--evaluator",
            "semantic",
            "--shard-count",
            "4",
            "--shard-index",
            "2",
        ]
    )
    assert named.evaluator == "semantic"
    assert named.semantic is False
    assert named.shard_count == 4
    assert named.shard_index == 2


def test_property_requirement_parser_is_explicit_and_fail_closed() -> None:
    assert parse_property_requirements(
        [
            "source_provenance=satisfied",
            "bounded_execution=not_satisfied",
        ]
    ) == {
        PropertyName.SOURCE_PROVENANCE:
            DatasetPropertyState.SATISFIED,
        PropertyName.BOUNDED_EXECUTION:
            DatasetPropertyState.NOT_SATISFIED,
    }
    with pytest.raises(ValueError, match="PROPERTY=STATE"):
        parse_property_requirements(["source_provenance"])
    with pytest.raises(ValueError, match="unknown dataset property"):
        parse_property_requirements(["not_a_property=satisfied"])
    with pytest.raises(ValueError, match="conflicting"):
        parse_property_requirements(
            [
                "source_provenance=satisfied",
                "source_provenance=unknown",
            ]
        )
