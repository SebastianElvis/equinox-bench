# Clarified Research Goal

## Original Goal

Design a very difficult evaluation benchmark for AI agents that write TLA+
formal specifications, targeting a pass rate below 40% for frontier agents.

## Clarification

The benchmark task is natural-language-to-TLA+ specification generation. The
natural-language inputs describe concurrent or distributed protocols of the
kind studied at venues such as PODC and PPoPP. The task is not to recover a
model from source code or a repository, and it is not primarily a theorem-proof
generation benchmark.

## Refined Goal

Construct a benchmark in which an agent receives an English description of a
concurrent or distributed protocol—including its system model, state,
transitions, fault/timing assumptions, and required safety or liveness
properties—and must produce a complete executable TLA+ module and TLC
configuration that faithfully characterize the intended protocol.

## Scope

In scope:

- shared-memory concurrency and synchronization algorithms;
- message-passing distributed protocols;
- crash-fault, omission-fault, and Byzantine protocols;
- synchronous, asynchronous, and partially synchronous models;
- safety, liveness, fairness, and refinement-sensitive specifications;
- single- and multi-module TLA+ outputs;
- interactive use of SANY and TLC within a fixed agent budget.

Out of scope:

- implementation-to-TLA+ translation as the primary task;
- generic program pre/postcondition generation;
- proof generation when the specification is already supplied;
- exact textual reproduction of a reference TLA+ module.

## Key Assumptions

- Every task explicitly states the process set, communication medium, timing
  model, fault model, fault threshold, fairness assumptions, and initial
  configuration.
- The prose may contain realistic cross-references and distributed-algorithm
  terminology, but it must not require access to an external paper during the
  evaluation.
- Private semantic tests are derived from an expert-authored oracle model;
  the reference model itself is not exposed.
- Correctness is behavioral, not textual: multiple non-isomorphic TLA+ models
  may be accepted if they implement the intended abstraction.
- The primary score is pass@1 for a fixed-budget interactive agent run.

## Success Criteria

- At least 100 and preferably about 150 contamination-resistant tasks.
- Frontier-agent pass@1 below 40% on a private pilot, with a desired calibration
  point around 25–30%.
- Machine-checkable evaluation of both allowed and forbidden behaviors.
- Explicit anti-vacuity, safety, and liveness gates.
- Coverage of multiple concurrency and distributed-computing models rather
  than concentration on simple mutual exclusion examples.
