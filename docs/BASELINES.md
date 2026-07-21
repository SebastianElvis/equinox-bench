# Frontier baseline protocol

This document defines the current baseline policy. Per-run evidence belongs in
hash-linked calibration records, not in this protocol document.

## Systems

The required frontier systems are:

- Codex with GPT-5.6 Sol;
- Claude Code with Claude Fable 5.

The release study must also include one strong open-weight coding model, one
one-shot no-tools baseline, and one verifier-enabled generic agent.

## Budget

Each run receives:

- 90 minutes;
- 5,000,000 measured tokens;
- 300 tool calls;
- 8 CPUs;
- 16 GiB RAM;
- local TLA+ documentation, SANY, TLC, and the PlusCal translator;
- no network access.

The runner must record the exact model, CLI version, seed, sandbox policy,
effective CPU and memory limits, token accounting mode, tool calls, wall time,
and terminal status.

## Eligibility

Provider capacity and transport failures are ineligible and must be rerun in
the same seed slot. Budget failures, malformed packages, and semantic failures
are eligible failures.

Simple-evaluator runs are diagnostic only. They may report package, SANY, TLC,
API, reachability, and non-vacuity results, but they do not enter a correctness
score.

A task may enter a semantic score only after it has a validated bounded
binding to its pinned upstream oracle. The binding must identify effective
`Init`, `Next`, observable state, constants, substitutions, constraints, and
the exact finite configuration. An exact-source identity candidate must pass
both behavioral directions.

## Reported scores

The primary result is mean pass@1 across three published seeds and all 150
scored tasks. Also report pass@3, gate-level diagnostics, resource use, domain
and category breakdowns, and lineage-hierarchical confidence intervals.

Do not combine selected-task pilots, simple-evaluator results, ineligible
runs, or tasks without validated semantic bindings with the official score.
The release target is below 40% pass@1 for each required frontier system and
at least 10% success on anchor tasks.
