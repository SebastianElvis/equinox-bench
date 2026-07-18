from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Observation:
    lineage: str
    run_seed: int
    passed: bool


def mean_pass_at_1(observations: list[Observation]) -> float:
    if not observations:
        raise ValueError("at least one observation is required")
    return sum(item.passed for item in observations) / len(observations)


def pass_at_k(run_outcomes: list[bool], k: int = 3) -> bool:
    if len(run_outcomes) != k:
        raise ValueError(f"expected exactly {k} outcomes")
    return any(run_outcomes)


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

