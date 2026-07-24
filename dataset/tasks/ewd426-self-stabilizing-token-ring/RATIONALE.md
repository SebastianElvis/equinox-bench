# EWD 426 Self-Stabilizing Token Ring

## Summary

This package imports the official TLA+ Examples specification of Dijkstra's self-stabilizing token-ring algorithm. It begins from arbitrary counter values and requires weak fairness to converge to a unique-token regime.

## Why selected

It adds a classic topology-sensitive coordination protocol with a temporal stabilization obligation, rather than another spanning-tree or membership model. Arbitrary initial corruption and eventual convergence make it especially useful for evaluating liveness formalization.

## Criteria

**Required behavior.**

The scored `prompt.md` is the authoritative natural-language task definition. A candidate must implement `interface.yaml`. The machine-readable semantic contract and TLC configuration support validation. They do not add protocol behavior.

**Semantic discriminators.**

The curator has not recorded task-specific near-miss semantics. Treat this omission as a curation gap. Machine evidence alone does not explain why the task discriminates between plausible models.

**Scope and assumptions.**

The curator has not recorded task-specific finite scopes or abstraction assumptions. A bounded source execution is diagnostic evidence only. It does not define the protocol.

## Evidence

<!-- tlacurator:evidence:start -->
| Property | State | Explanation |
|---|---|---|
| `source_provenance` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `not_satisfied` | the recorded bounded execution did not pass. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
| `semantic_validation` | `unknown` | semantic validation evidence is incomplete. |
| `evaluator_validation` | `unknown` | an evaluator manifest is not present. |
<!-- tlacurator:evidence:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `not_satisfied`: the recorded bounded execution did not pass.
- `semantic_validation` is `unknown`: semantic validation evidence is incomplete.
- `evaluator_validation` is `unknown`: an evaluator manifest is not present.
<!-- tlacurator:gaps:end -->

## Provenance

The importer copied and hashed the root, configuration, manifest, dependency closure, and license byte-for-byte. SANY succeeds under TLA+ Tools 1.7.4; the upstream configuration's newer `ALIAS` directive is not accepted by the pinned TLC release. Package status remains `imported`.

**References.**

- [Immutable upstream executable root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd426/TokenRing.tla)
- [Immutable upstream exhaustive configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd426/TokenRing.cfg)
- [Immutable official family manifest](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd426/manifest.json)
- [EWD 426 manuscript](https://www.cs.utexas.edu/~EWD/transcriptions/EWD04xx/EWD426.html)
- [Pinned official Examples family](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd426)
