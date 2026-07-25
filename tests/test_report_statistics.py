from tla_agent_bench.report.statistics import (
    Observation,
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

