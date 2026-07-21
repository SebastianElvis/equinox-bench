# Calibration decisions

## Purpose

An exact-source identity pass is necessary, but it is not enough to admit a
task to the official score. The unchanged upstream source can pass both
behavioral directions while other required gates are still missing.

[`registry/calibration-decisions.yaml`](../registry/calibration-decisions.yaml)
is the fail-closed admission registry. A task not listed there has calibration
state `not_started`. An `accepted` decision is valid only when all required
checks are true and two independent reviewers are recorded.

## Required evidence

Each accepted decision must hash-link evidence for:

1. pinned source and license;
2. exact finite configuration;
3. observable state, `Init`, and `Next` bindings;
4. constants, substitutions, state constraints, and action constraints;
5. exact-source identity in both behavioral directions;
6. required-action reachability;
7. positive and negative trace discrimination;
8. hidden safety checks;
9. liveness and fairness checks when the task requires them;
10. constant-scope and participant-permutation robustness.

Simple-evaluator results and frontier-agent runs are diagnostic only. They
cannot satisfy these checks and cannot create an accepted decision.

## Decision record

An accepted or rejected task record will contain:

- the task ID and decision;
- two reviewer IDs and the decision date;
- one Boolean and one evidence reference for every required check;
- the exact identity report path and SHA-256 hash;
- a short reason for rejection or acceptance.

The generated task-state registry will validate every reference against the
committed file at `HEAD`. Missing, stale, partial, or malformed evidence keeps
the task out of the official score.
