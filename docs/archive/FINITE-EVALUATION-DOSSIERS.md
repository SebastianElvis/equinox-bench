# Mechanically generated finite-evaluation dossiers

Finite-evaluation dossiers record the exact bounded evidence supporting a
semantic contract. They are evidence summaries, not new executions and not
unbounded correctness claims.

## Admission rule

`scripts/build_finite_evaluation_dossiers.py` enumerates committed
`breadth-tasks/*/semantic-contract.yaml` files from Git `HEAD`. A task receives
a generated version 1.0 dossier only when all of the following hold:

1. exactly one committed registry record classifies the task as `pass` with
   `semantic_pass: true` and `semantic_equivalence_assessed: true`;
2. both `oracle_behavior_in_candidate` and
   `candidate_behavior_in_oracle` have verdict `pass` and exact generated,
   distinct, depth, and duration measurements;
3. the committed semantic contract parses to the contract represented by the
   gold record;
4. `semantic-small.cfg` is byte-for-byte the promoted constants-only scope;
5. the root, selected source configuration, and every manifest-listed artifact
   file are committed and match their immutable SHA-256 values; and
6. the frozen report records a Docker image, disabled network, sequential
   execution, and an exact per-direction timeout.

Missing, duplicate, ambiguous, timed-out, non-exhaustive, or byte-drifted
evidence fails closed. The generator never guesses constants, normalizes a
scope, reruns TLC, or converts an infrastructure result into a semantic result.

## Current result

The version 1 audit covers 63 committed breadth-task semantic contracts:

- 53 exact dossiers generated;
- 9 tasks rejected because no committed passing bidirectional gold record is
  available; and
- 1 task (`practical-smr-multipaxos`) rejected because its committed
  `semantic-small.cfg` is not byte-identical to the promoted scope in the
  frozen passing report.

Each generated dossier pins its manifest, semantic contract, finite config,
gold report, upstream repository and commit, complete manifest artifact list,
reported execution limits, and the exact measurements for both refinement
directions. `bounded_bidirectional_equivalence` is true only for this finite
identity-control scope; `unbounded_equivalence` is always false and
`official_benchmark_pass` remains null.

## Reproduction

Run:

```text
uv run python scripts/build_finite_evaluation_dossiers.py --check
```

Without `--check`, the command rewrites only the deterministic audit and the
mechanically eligible version 1.0 dossiers. Existing source-audit dossiers for
ineligible tasks are not rewritten.
