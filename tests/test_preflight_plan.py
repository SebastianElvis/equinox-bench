from __future__ import annotations

from tla_agent_bench.executor import AgentLimits
from tla_agent_bench.run.stages import _preflight_plan, fair_generation_jobs


class _Run:
    """A planned run stands in for the record the planner builds."""

    def __init__(self, task_id: str) -> None:
        self.task_id = task_id


class _Plan:
    def __init__(self, runs: list[_Run]) -> None:
        self.runs = runs

    def model_copy(self, *, update: dict) -> "_Plan":
        return _Plan(update["runs"])


def _plan(task_ids: list[str]) -> _Plan:
    return _Plan([_Run(task_id) for task_id in task_ids])


def test_a_preflight_spreads_over_the_sorted_tasks() -> None:
    # Sorted IDs put one source next to its siblings. Taking the first N would
    # sample one corner of the dataset, so the selection walks at a stride.
    plan = _plan([f"task-{index:02d}" for index in range(20)])
    chosen = sorted({run.task_id for run in _preflight_plan(plan, 4).runs})
    assert chosen == ["task-02", "task-07", "task-12", "task-17"]


def test_a_preflight_selects_the_same_tasks_every_time() -> None:
    plan = _plan([f"task-{index:02d}" for index in range(20)])
    first = [run.task_id for run in _preflight_plan(plan, 5).runs]
    second = [run.task_id for run in _preflight_plan(plan, 5).runs]
    assert first == second


def test_a_preflight_keeps_every_run_of_a_selected_task() -> None:
    # One task carries one run per seed. A preflight selects tasks, so it must
    # keep every seed of a task it selects.
    plan = _plan(["a", "a", "b", "b", "c", "c"])
    kept = _preflight_plan(plan, 2).runs
    assert sorted(run.task_id for run in kept) == ["a", "a", "c", "c"]


def test_a_preflight_wider_than_the_plan_keeps_the_plan() -> None:
    plan = _plan(["a", "b"])
    assert len(_preflight_plan(plan, 10).runs) == 2


def test_a_preflight_count_must_be_positive() -> None:
    import pytest

    with pytest.raises(ValueError):
        _preflight_plan(_plan(["a"]), 0)


def test_fair_generation_jobs_seats_every_run_at_its_allocation() -> None:
    # A run declares processors and a wall-clock budget. Seating more runs than
    # the host holds makes each one slower while its budget keeps running, so
    # the host would cause a budget failure.
    assert fair_generation_jobs(AgentLimits(cpus=8)) >= 1
    wide = fair_generation_jobs(AgentLimits(cpus=1))
    narrow = fair_generation_jobs(AgentLimits(cpus=64))
    assert wide >= narrow
    assert narrow == 1
