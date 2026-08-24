from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Callable

import pytest

from tla_agent_bench.executor import (
    AgentKind,
    AgentLimits,
    TokenEnforcement,
)
from tla_agent_bench.run.diagnostic import TaskAgentRunResult
from tla_agent_bench.models import DatasetPropertyState
from tla_agent_bench.run.batch import (
    EvaluatorName,
    REPOSITORY,
    evaluator_profile,
    execute_task_batch,
    plan_task_batch,
)
from tla_agent_bench.dataset import PropertyName
from tla_agent_bench.cli import _parser, read_task_set
from tla_dataset_curator.cli import _parser as _curator_parser
from tla_agent_bench.run.batch import parse_property_requirements, parse_seeds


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
        event_log="event-log.jsonl",
        stderr_log="stderr.log",
        workspace="workspace",
        limits=AgentLimits(),
        cli_version="fake",
        sandbox_profile="fake",
        task_manifest=f"dataset/tasks/{task_id}/hidden-eval-data/manifest.yaml",
    )


def test_report_k_defaults_to_three_and_accepts_twenty() -> None:
    parser = _parser()
    default = parser.parse_args(["summarize", "results"])
    follow_up = parser.parse_args(
        ["summarize", "results", "--k", "20"]
    )

    assert default.k == 3
    assert follow_up.k == 20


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

    assert plan.dataset_task_count == 207
    assert plan.evaluator is EvaluatorName.SIMPLE
    assert plan.selection_policy == "property_filter"
    assert plan.property_requirements == {}
    assert plan.selected_task_count == 2
    assert plan.run_count == 4
    assert [run.run_seed for run in plan.runs] == [1, 3, 1, 3]
    assert plan.official_pass is None
    assert plan.behavior_score is None
    assert all(run.official_pass is None for run in plan.runs)


def test_simple_plan_selects_all_tasks_without_behavior_evaluator_processes(
    tmp_path: Path,
) -> None:
    plan = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CODEX,
    )

    assert plan.dataset_task_count == 207
    assert plan.selected_task_count == 207
    assert plan.run_count == 207
    assert len({run.task_id for run in plan.runs}) == 207
    assert all(run.evaluator is EvaluatorName.SIMPLE for run in plan.runs)


def test_behavior_plan_uses_a_property_selected_task_set(
    tmp_path: Path,
) -> None:
    requirements = {
        PropertyName.BOUNDED_EXECUTION: DatasetPropertyState.SATISFIED,
        PropertyName.TASK_DEFINITION: DatasetPropertyState.SATISFIED,
    }
    plan = plan_task_batch(
        property_requirements=requirements,
        result_root=tmp_path,
        agent=AgentKind.CODEX,
        evaluator="behavior",
        task_ids=["abstract-thread-barrier"],
    )

    assert plan.selection_policy == "property_filter"
    assert plan.evaluator is EvaluatorName.BEHAVIOR
    assert plan.property_requirements == requirements
    assert plan.selected_task_count == 1
    assert plan.selected_task_count == len(plan.runs)


def test_behavior_plan_rejects_a_task_without_its_evaluator_files(
    tmp_path: Path,
) -> None:
    """A missing contract or config is an error, not a silent skip."""

    with pytest.raises(ValueError, match="lack required evaluator files"):
        plan_task_batch(
            result_root=tmp_path,
            agent=AgentKind.CODEX,
            evaluator="behavior",
            task_ids=["transaction-commit"],
        )


def test_named_evaluator_selects_the_behavior_profile() -> None:
    assert evaluator_profile("behavior").name is EvaluatorName.BEHAVIOR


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

    whole_ids = [run.task_id for run in whole.runs]
    shard_ids = [[run.task_id for run in plan.runs] for plan in shards]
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


def test_plan_task_filter_uses_benchmark_order_and_behavior_rejects_unmapped(
    tmp_path: Path,
) -> None:
    plan = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CLAUDE,
        task_ids=[
            "auxiliary-variable-lock",
            "abstract-thread-barrier",
        ],
    )
    assert [run.task_id for run in plan.runs] == [
        "abstract-thread-barrier",
        "auxiliary-variable-lock",
    ]

    simple = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CLAUDE,
        task_ids=["standard-raft"],
    )
    assert [run.task_id for run in simple.runs] == ["standard-raft"]

    with pytest.raises(ValueError, match="lack required evaluator files"):
        plan_task_batch(
            result_root=tmp_path,
            agent=AgentKind.CLAUDE,
            task_ids=["standard-raft"],
            evaluator="behavior",
        )


def test_plan_skips_only_matching_terminal_run_records(tmp_path: Path) -> None:
    result = _result(
        "abstract-thread-barrier",
        AgentKind.CODEX,
        "gpt-5.6-sol",
        1,
    )
    _write_terminal(tmp_path, result)

    plan = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CODEX,
        task_ids=["abstract-thread-barrier"],
    )
    assert plan.runs[0].terminal_run_exists is True

    payload = json.loads(
        Path(plan.runs[0].result_path).read_text(encoding="utf-8")
    )
    payload["model"] = "a-different-model"
    Path(plan.runs[0].result_path).write_text(
        json.dumps(payload),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="does not match run"):
        plan_task_batch(
            result_root=tmp_path,
            agent=AgentKind.CODEX,
            task_ids=["abstract-thread-barrier"],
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
        task_id = manifest.parent.parent.name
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
        jobs=1,
    )

    assert calls == [run.task_id for run in plan.runs]
    assert execution.completed_count == 2
    assert execution.orchestration_error_count == 0
    assert execution.official_pass is None
    assert execution.behavior_score is None
    assert all(outcome.official_pass is None for outcome in execution.outcomes)
    assert all(
        outcome.eligible_for_official_score is False
        for outcome in execution.outcomes
    )


def _recording_agent(
    calls: list[str],
    lock: threading.Lock | None = None,
    delay: Callable[[int], float] | None = None,
):
    """Build a fake agent runner that records the order it was called in."""

    def fake_agent(
        manifest: Path,
        result_root: Path,
        **kwargs: object,
    ) -> TaskAgentRunResult:
        task_id = manifest.parent.parent.name
        if delay is not None:
            time.sleep(delay(len(calls)))
        if lock is not None:
            with lock:
                calls.append(task_id)
        else:
            calls.append(task_id)
        return _result(
            task_id,
            kwargs["agent"],  # type: ignore[arg-type]
            str(kwargs["model"]),
            int(kwargs["run_seed"]),  # type: ignore[arg-type]
        )

    return fake_agent


def test_concurrent_execution_records_the_serial_outcome_order(
    tmp_path: Path,
) -> None:
    # Runs finish in host timing order. The record must still follow plan
    # order, so a concurrent batch aggregates exactly like a serial one.
    plan = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CODEX,
        seeds=[1],
        limit=8,
    )
    lock = threading.Lock()
    calls: list[str] = []

    execution = execute_task_batch(
        plan,
        result_root=tmp_path,
        limits=AgentLimits(),
        diagnostic_timeout_seconds=30,
        agent_runner=_recording_agent(
            calls,
            lock,
            delay=lambda index: 0.02 - 0.002 * index,
        ),
        jobs=4,
    )

    assert [outcome.run_id for outcome in execution.outcomes] == [
        run.run_id for run in plan.runs
    ]
    assert execution.completed_count == 8
    assert sorted(calls) == sorted(run.task_id for run in plan.runs)


def test_a_serial_batch_and_a_concurrent_batch_agree(tmp_path: Path) -> None:
    serial_root = tmp_path / "serial"
    concurrent_root = tmp_path / "concurrent"
    serial_root.mkdir()
    concurrent_root.mkdir()

    def _execute(root: Path, jobs: int):
        plan = plan_task_batch(
            result_root=root,
            agent=AgentKind.CODEX,
            seeds=[1, 2],
            limit=4,
        )
        return execute_task_batch(
            plan,
            result_root=root,
            limits=AgentLimits(),
            diagnostic_timeout_seconds=30,
            agent_runner=_recording_agent([], threading.Lock()),
            jobs=jobs,
        )

    serial = _execute(serial_root, 1)
    concurrent = _execute(concurrent_root, 4)

    assert [outcome.run_id for outcome in serial.outcomes] == [
        outcome.run_id for outcome in concurrent.outcomes
    ]
    assert serial.completed_count == concurrent.completed_count


def test_concurrent_execution_bounds_running_agents(tmp_path: Path) -> None:
    plan = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CODEX,
        seeds=[1],
        limit=9,
    )
    lock = threading.Lock()
    state = {"running": 0, "peak": 0}

    def fake_agent(
        manifest: Path,
        result_root: Path,
        **kwargs: object,
    ) -> TaskAgentRunResult:
        with lock:
            state["running"] += 1
            state["peak"] = max(state["peak"], state["running"])
        time.sleep(0.02)
        with lock:
            state["running"] -= 1
        return _result(
            manifest.parent.parent.name,
            kwargs["agent"],  # type: ignore[arg-type]
            str(kwargs["model"]),
            int(kwargs["run_seed"]),  # type: ignore[arg-type]
        )

    execute_task_batch(
        plan,
        result_root=tmp_path,
        limits=AgentLimits(),
        diagnostic_timeout_seconds=30,
        agent_runner=fake_agent,
        jobs=3,
    )

    assert state["peak"] <= 3


def test_one_failing_run_does_not_stop_its_siblings(tmp_path: Path) -> None:
    plan = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CODEX,
        seeds=[1],
        limit=4,
    )
    failing = plan.runs[1].task_id

    def fake_agent(
        manifest: Path,
        result_root: Path,
        **kwargs: object,
    ) -> TaskAgentRunResult:
        if manifest.parent.parent.name == failing:
            raise RuntimeError("model provider refused the request")
        return _result(
            manifest.parent.parent.name,
            kwargs["agent"],  # type: ignore[arg-type]
            str(kwargs["model"]),
            int(kwargs["run_seed"]),  # type: ignore[arg-type]
        )

    execution = execute_task_batch(
        plan,
        result_root=tmp_path,
        limits=AgentLimits(),
        diagnostic_timeout_seconds=30,
        agent_runner=fake_agent,
        jobs=4,
    )

    assert execution.orchestration_error_count == 1
    assert execution.completed_count == 3
    assert execution.outcomes[1].status == "orchestration_error"
    assert "refused" in (execution.outcomes[1].error or "")



def test_execute_rejects_a_job_count_below_one(tmp_path: Path) -> None:
    plan = plan_task_batch(
        result_root=tmp_path,
        agent=AgentKind.CODEX,
        limit=1,
    )

    with pytest.raises(ValueError, match="jobs must be at least one"):
        execute_task_batch(
            plan,
            result_root=tmp_path,
            limits=AgentLimits(),
            diagnostic_timeout_seconds=30,
            jobs=0,
        )



def test_seed_parser_and_cli_dry_run_interface() -> None:
    assert parse_seeds("1,3,3,5") == [1, 3, 5]
    with pytest.raises(ValueError, match="positive"):
        parse_seeds("0")

    args = _curator_parser().parse_args(
        [
            "run-batch",
            "--agent",
            "codex",
            "--seeds",
            "1,2",
            "--limit",
            "3",
            "--task-id",
            "abstract-thread-barrier",
            "--require",
            "source_record=satisfied",
            "--dry-run",
            "--evaluator",
            "behavior",
        ]
    )
    assert args.command == "run-batch"
    assert args.metadata == REPOSITORY / "dataset/metadata.yaml"
    assert args.require == ["source_record=satisfied"]
    assert args.dry_run is True
    assert args.evaluator == "behavior"
    assert args.shard_count == 1
    assert args.shard_index == 0
    assert args.wall_time_seconds == 5_400
    assert args.token_limit == 20_000_000
    assert args.tool_call_limit == 300

    named = _curator_parser().parse_args(
        [
            "run-batch",
            "--agent",
            "codex",
            "--evaluator",
            "behavior",
            "--shard-count",
            "4",
            "--shard-index",
            "2",
        ]
    )
    assert named.evaluator == "behavior"
    assert named.shard_count == 4
    assert named.shard_index == 2


def test_scored_evaluation_reads_an_experiment_task_set(tmp_path: Path) -> None:
    task_set = tmp_path / "plan.json"
    task_set.write_text(
        json.dumps({"task_ids": ["task-b", "task-a"]}),
        encoding="utf-8",
    )

    assert read_task_set(task_set) == ["task-b", "task-a"]
    args = _parser().parse_args(
        [
            "run",
            "results/rq3-repeat",
            "--agent",
            "codex",
            "--task-set",
            str(task_set),
        ]
    )
    assert args.task_set == task_set

    task_set.write_text(json.dumps({"task_ids": ["task-a", 2]}), encoding="utf-8")
    with pytest.raises(ValueError, match="nonempty strings"):
        read_task_set(task_set)


def test_property_requirement_parser_is_explicit_and_reports_explicit_error() -> None:
    assert parse_property_requirements(
        [
            "source_record=satisfied",
            "bounded_execution=not_satisfied",
        ]
    ) == {
        PropertyName.SOURCE_RECORD:
            DatasetPropertyState.SATISFIED,
        PropertyName.BOUNDED_EXECUTION:
            DatasetPropertyState.NOT_SATISFIED,
    }
    with pytest.raises(ValueError, match="PROPERTY=STATE"):
        parse_property_requirements(["source_record"])
    with pytest.raises(ValueError, match="unknown dataset property"):
        parse_property_requirements(["not_a_property=satisfied"])
    with pytest.raises(ValueError, match="conflicting"):
        parse_property_requirements(
            [
                "source_record=satisfied",
                "source_record=unknown",
            ]
        )
