import pytest

from tla_agent_bench.report.statistics import (
    Observation,
    clopper_pearson_interval,
    hierarchical_bootstrap_ci,
    mean_pass_at_1,
)


def test_scores_and_hierarchical_interval_are_deterministic() -> None:
    observations = [
        Observation("a", 1, True),
        Observation("a", 2, False),
        Observation("b", 1, True),
        Observation("b", 2, True),
    ]
    assert mean_pass_at_1(observations) == 0.75
    first = hierarchical_bootstrap_ci(observations, replicates=500, seed=42)
    second = hierarchical_bootstrap_ci(observations, replicates=500, seed=42)
    assert first == second
    assert 0 <= first[0] <= first[1] <= 1


def test_the_exact_interval_matches_the_published_boundary_values() -> None:
    """A boundary rate keeps a one-sided interval, which is why we use it.

    12 of 12 gives the textbook 95% lower bound of 0.7354, and 0 of 12 gives
    the mirror image. A normal approximation reports a zero-width interval at
    both ends.
    """

    low, high = clopper_pearson_interval(12, 12)
    assert high == pytest.approx(1.0)
    assert low == pytest.approx(0.7354, abs=1e-4)

    low, high = clopper_pearson_interval(0, 12)
    assert low == pytest.approx(0.0)
    assert high == pytest.approx(0.2646, abs=1e-4)

    low, high = clopper_pearson_interval(2, 12)
    assert (low, high) == pytest.approx((0.0209, 0.4841), abs=1e-4)


def test_the_exact_interval_rejects_an_impossible_count() -> None:
    with pytest.raises(ValueError):
        clopper_pearson_interval(5, 3)
    with pytest.raises(ValueError):
        clopper_pearson_interval(0, 0)

