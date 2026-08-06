from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass
from math import comb, sqrt


@dataclass(frozen=True)
class Observation:
    lineage: str
    run_seed: int
    passed: bool


def mean_pass_at_1(observations: list[Observation]) -> float:
    if not observations:
        raise ValueError("at least one observation is required")
    return sum(item.passed for item in observations) / len(observations)


def hierarchical_bootstrap_ci(
    observations: list[Observation],
    *,
    replicates: int = 10_000,
    confidence: float = 0.95,
    seed: int = 0,
) -> tuple[float, float]:
    if not observations:
        raise ValueError("at least one observation is required")
    if replicates < 100:
        raise ValueError("replicates must be at least 100")
    grouped: dict[str, dict[int, list[bool]]] = defaultdict(lambda: defaultdict(list))
    for item in observations:
        grouped[item.lineage][item.run_seed].append(item.passed)
    lineages = sorted(grouped)
    rng = random.Random(seed)
    samples: list[float] = []
    for _ in range(replicates):
        values: list[bool] = []
        for _ in lineages:
            lineage = rng.choice(lineages)
            seeds = sorted(grouped[lineage])
            sampled_seed = rng.choice(seeds)
            task_values = grouped[lineage][sampled_seed]
            values.extend(rng.choice(task_values) for _ in task_values)
        samples.append(sum(values) / len(values))
    samples.sort()
    alpha = (1.0 - confidence) / 2.0
    low = samples[int(alpha * (replicates - 1))]
    high = samples[int((1.0 - alpha) * (replicates - 1))]
    return low, high


def phi_coefficient(
    both: int, first_only: int, second_only: int, neither: int
) -> float | None:
    """Report how strongly two binary outcomes agree over one input set.

    The four counts form a 2x2 table over the same runs. The value is 0 when
    the two outcomes are independent, 1 when they always agree, and -1 when
    they always disagree. Return `None` when one margin is empty, because the
    coefficient is undefined then.
    """

    counts = (both, first_only, second_only, neither)
    if any(isinstance(value, bool) or value < 0 for value in counts):
        raise ValueError("each cell count must be a non-negative integer")
    margins = (
        both + first_only,
        second_only + neither,
        both + second_only,
        first_only + neither,
    )
    if any(margin == 0 for margin in margins):
        return None
    numerator = both * neither - first_only * second_only
    denominator = 1.0
    for margin in margins:
        denominator *= margin
    return numerator / sqrt(denominator)


def clopper_pearson_interval(
    successes: int, trials: int, *, confidence: float = 0.95
) -> tuple[float, float]:
    """Report the exact binomial interval for one task.

    A scored task can hold several runs, and some rates sit at a boundary.
    Thus, a normal approximation is not safe. This interval treats the runs of
    one task as independent. Use `hierarchical_bootstrap_ci` for a rate that
    pools more than one task.
    """

    if trials <= 0:
        raise ValueError("trials must be positive")
    if not 0 <= successes <= trials:
        raise ValueError("successes must lie between 0 and trials")
    alpha = 1.0 - confidence

    def at_least(probability: float) -> float:
        return sum(
            comb(trials, index)
            * probability**index
            * (1.0 - probability) ** (trials - index)
            for index in range(successes, trials + 1)
        )

    def at_most(probability: float) -> float:
        return sum(
            comb(trials, index)
            * probability**index
            * (1.0 - probability) ** (trials - index)
            for index in range(0, successes + 1)
        )

    low = 0.0
    if successes > 0:
        bound_low, bound_high = 0.0, 1.0
        for _ in range(200):
            middle = (bound_low + bound_high) / 2.0
            if at_least(middle) < alpha / 2.0:
                bound_low = middle
            else:
                bound_high = middle
        low = bound_low

    high = 1.0
    if successes < trials:
        bound_low, bound_high = 0.0, 1.0
        for _ in range(200):
            middle = (bound_low + bound_high) / 2.0
            if at_most(middle) > alpha / 2.0:
                bound_low = middle
            else:
                bound_high = middle
        high = bound_low

    return low, high
