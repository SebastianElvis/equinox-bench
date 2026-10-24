"""The estimators that the reported result needs.

The evaluation reports one measure: pass@k over the attempts of one task. The
attempt-level estimators are gone. A second reported rate would tell a second
story about the same runs.
"""

from __future__ import annotations

import random
from math import comb, sqrt
from statistics import NormalDist


def pass_at_k(successes: int, attempts: int, k: int) -> float:
    """Report the chance that k drawn attempts of one task contain a pass.

    This is the unbiased estimator: one minus the share of k-subsets that hold
    no passing attempt. A campaign that runs exactly k attempts leaves one
    subset, so the value is 1 when the task passed at least once and 0
    otherwise. A campaign that runs more attempts than k keeps the estimator
    informative, which is why the general form lives here.
    """

    if attempts <= 0:
        raise ValueError("attempts must be positive")
    if not 0 <= successes <= attempts:
        raise ValueError("successes must lie between 0 and attempts")
    if not 1 <= k <= attempts:
        raise ValueError("k must lie between 1 and the attempt count")
    failures = attempts - successes
    if failures < k:
        return 1.0
    return 1.0 - comb(failures, k) / comb(attempts, k)


def task_cluster_bootstrap_ci(
    clusters: list[list[float]],
    *,
    replicates: int = 10_000,
    confidence: float = 0.95,
    seed: int = 0,
) -> tuple[float, float]:
    """Report the interval of a task-level rate by resampling tasks alone.

    One cluster holds every pass@k value of one task, so a task that four
    configurations attempted contributes four values and enters or leaves a
    resample whole. An attempt-level rate would instead resample tasks and
    then seeds. That is wrong for pass@k: the seeds of one task already
    produced that task's outcome, so resampling them would change the
    measurement rather than measure its uncertainty.
    """

    if not clusters or not any(clusters):
        raise ValueError("at least one task rate is required")
    if replicates < 100:
        raise ValueError("replicates must be at least 100")
    rng = random.Random(seed)
    samples = []
    for _ in range(replicates):
        drawn = [rate for _ in clusters for rate in rng.choice(clusters)]
        samples.append(sum(drawn) / len(drawn))
    samples.sort()
    alpha = (1.0 - confidence) / 2.0
    return (
        samples[int(alpha * (replicates - 1))],
        samples[int((1.0 - alpha) * (replicates - 1))],
    )


def wilson_interval(
    successes: int, trials: int, *, confidence: float = 0.95
) -> tuple[float, float]:
    """Report the interval of one binary rate by the Wilson score method.

    Pass@k over planned task groups is one Bernoulli trial for each task, so
    this interval states the sampling uncertainty of a reported rate. The
    Wilson method stays inside 0 and 1 and keeps its coverage near the nominal
    level at a small trial count, which the normal approximation does not.
    """

    if trials <= 0:
        raise ValueError("trials must be positive")
    if not 0 <= successes <= trials:
        raise ValueError("successes must lie between 0 and trials")
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence must lie between 0 and 1")
    z = NormalDist().inv_cdf(1.0 - (1.0 - confidence) / 2.0)
    rate = successes / trials
    shift = z * z / trials
    centre = (rate + shift / 2.0) / (1.0 + shift)
    half = (
        z
        / (1.0 + shift)
        * sqrt(rate * (1.0 - rate) / trials + shift / (4.0 * trials))
    )
    return (max(0.0, centre - half), min(1.0, centre + half))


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


def exact_mcnemar_p(first_only: int, second_only: int) -> float:
    """Report the two-sided exact McNemar p-value for two paired outcomes.

    Only the discordant tasks carry evidence. Under the null hypothesis each
    discordant task favours either side with probability one half, so the
    test is an exact binomial test on the smaller discordant count.
    """

    if any(isinstance(value, bool) or value < 0 for value in (first_only, second_only)):
        raise ValueError("each discordant count must be a non-negative integer")
    discordant = first_only + second_only
    if discordant == 0:
        return 1.0
    tail = sum(comb(discordant, i) for i in range(min(first_only, second_only) + 1))
    return min(1.0, 2.0 * tail / 2**discordant)


def cluster_sign_flip_p(differences: list[int], *, max_clusters: int = 20) -> float:
    """Report the two-sided exact sign-flip p-value over paired clusters.

    One value is the summed paired difference of one cluster, for example all
    tasks from one source repository. The test flips the sign of whole
    clusters, so related tasks never count as independent evidence. A zero
    cluster does not change the statistic and leaves the enumeration.
    """

    nonzero = [value for value in differences if value != 0]
    if len(nonzero) > max_clusters:
        raise ValueError("too many nonzero clusters for exact enumeration")
    observed = abs(sum(nonzero))
    if observed == 0:
        return 1.0
    extreme = 0
    for signs in range(2 ** len(nonzero)):
        total = sum(
            -value if signs >> index & 1 else value
            for index, value in enumerate(nonzero)
        )
        extreme += abs(total) >= observed
    return extreme / 2 ** len(nonzero)


def holm_adjust(p_values: list[float]) -> list[float]:
    """Return the Holm step-down adjusted p-values in the input order.

    The adjustment controls the family-wise error rate over all comparisons
    without an independence assumption.
    """

    if any(not 0.0 <= value <= 1.0 for value in p_values):
        raise ValueError("each p-value must lie between 0 and 1")
    order = sorted(range(len(p_values)), key=lambda index: p_values[index])
    adjusted = [0.0] * len(p_values)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (len(p_values) - rank) * p_values[index]))
        adjusted[index] = running
    return adjusted
