import pytest

from tla_agent_bench.report.statistics import (
    pass_at_k,
    task_cluster_bootstrap_ci,
)


def test_pass_at_k_over_exactly_k_attempts_asks_only_for_one_pass() -> None:
    """The campaign runs three attempts and reports pass@3.

    One k-subset exists then, so the value is 1 when any attempt passed. The
    general estimator must still agree with the textbook value when a task
    runs more attempts than k.
    """

    assert pass_at_k(0, 3, 3) == 0.0
    assert pass_at_k(1, 3, 3) == 1.0
    assert pass_at_k(3, 3, 3) == 1.0

    # 5 attempts, 1 pass: a 3-subset misses it with probability C(4,3)/C(5,3).
    assert pass_at_k(1, 5, 3) == pytest.approx(1.0 - 4 / 10)
    assert pass_at_k(1, 5, 1) == pytest.approx(0.2)


def test_pass_at_k_rejects_a_count_it_cannot_estimate() -> None:
    with pytest.raises(ValueError):
        pass_at_k(4, 3, 3)
    with pytest.raises(ValueError):
        pass_at_k(1, 3, 4)
    with pytest.raises(ValueError):
        pass_at_k(1, 0, 1)


def test_the_task_cluster_interval_holds_each_task_rate_fixed() -> None:
    """pass@k needs a task-only bootstrap, and it must be deterministic."""

    clusters = [[1.0], [0.0], [1.0], [0.0], [1.0], [0.0], [1.0], [0.0]]
    first = task_cluster_bootstrap_ci(clusters, replicates=500, seed=11)
    second = task_cluster_bootstrap_ci(clusters, replicates=500, seed=11)
    assert first == second
    assert 0.0 <= first[0] <= 0.5 <= first[1] <= 1.0

    # Every task agrees, so no resample can disagree.
    assert task_cluster_bootstrap_ci([[1.0], [1.0], [1.0]], replicates=500) == (1.0, 1.0)

    # A task that four configurations attempted enters a resample whole.
    both = task_cluster_bootstrap_ci([[1.0, 0.0], [1.0, 0.0]], replicates=500)
    assert both == (0.5, 0.5)
