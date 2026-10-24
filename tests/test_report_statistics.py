import pytest

from tla_agent_bench.report.statistics import (
    cluster_sign_flip_p,
    exact_mcnemar_p,
    holm_adjust,
    pass_at_k,
    task_cluster_bootstrap_ci,
    wilson_interval,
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


def test_wilson_interval_brackets_the_reported_rate() -> None:
    """The interval holds the rate and stays inside 0 and 1.

    The paper prints this interval for each agent's pass@3 over 115 planned
    task groups, so the published value must reproduce here.
    """

    low, high = wilson_interval(40, 115)
    assert low < 40 / 115 < high
    assert (round(100 * low, 1), round(100 * high, 1)) == (26.7, 43.9)

    # A rate at either end stays in range instead of leaving [0, 1].
    assert wilson_interval(0, 115)[0] == 0.0
    assert wilson_interval(115, 115)[1] == pytest.approx(1.0)


def test_wilson_interval_rejects_an_impossible_count() -> None:
    with pytest.raises(ValueError):
        wilson_interval(116, 115)
    with pytest.raises(ValueError):
        wilson_interval(1, 0)
    with pytest.raises(ValueError):
        wilson_interval(1, 115, confidence=1.0)


def test_exact_mcnemar_uses_only_the_discordant_tasks() -> None:
    assert exact_mcnemar_p(0, 0) == 1.0
    # 15 discordant tasks all favour one side: 2 * 0.5**15.
    assert exact_mcnemar_p(15, 0) == pytest.approx(2 / 2**15)
    assert exact_mcnemar_p(2, 6) == exact_mcnemar_p(6, 2)
    assert exact_mcnemar_p(3, 3) == 1.0
    with pytest.raises(ValueError):
        exact_mcnemar_p(-1, 2)


def test_cluster_sign_flip_counts_one_cluster_as_one_unit() -> None:
    # Fifteen tasks in one cluster are one unit: two sign patterns, both extreme.
    assert cluster_sign_flip_p([15, 0, 0]) == 1.0
    # Four equal clusters: only the all-positive and all-negative patterns reach 4.
    assert cluster_sign_flip_p([1, 1, 1, 1]) == pytest.approx(2 / 16)
    assert cluster_sign_flip_p([0, 0]) == 1.0
    with pytest.raises(ValueError):
        cluster_sign_flip_p([1] * 21)


def test_holm_adjustment_is_monotone_in_the_input_order() -> None:
    assert holm_adjust([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert holm_adjust([]) == []
    with pytest.raises(ValueError):
        holm_adjust([1.5])
