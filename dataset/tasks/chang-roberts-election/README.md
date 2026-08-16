# Chang–Roberts ring election: curation rationale

## Summary

The task reconstructs an operational leader-election state machine for a
unidirectional ring with unique numeric identifiers, optional concurrent
initiators, selective message extinction, and source-justified weak fairness.

## Why selected

It is compact but behaviorally brittle: direction, identifier comparison,
send-versus-receive position, candidate loss, non-initiator forwarding,
startup control, and fairness all affect the elected node. These yield strong
behavioral discriminators without relying on textual similarity.

## Criteria

**Required behavior.**

The scored `task-input/prompt.md` is the authoritative natural-language task definition. A candidate must implement the observable declaration in `hidden-eval-data/manifest.yaml`. The machine-readable source adapter and TLC configuration support validation. They do not add protocol behavior.

**Behavior discriminators.**

- startup sends only for initiators;
- sent identifiers go to the successor, never the sender;
- lost nodes forward every received identifier;
- the pinned module elects the smallest initiating identifier;
- a winner appears only after its own identifier completes the ring;
- liveness requires at least one initiator and per-node weak fairness.

**Scope and assumptions.**

- Edge: one node, isolating startup and self-return election.
- Small: three nodes with identifiers `<<3,1,2>>`, the official model order.
- Medium: four nodes with identifiers `<<4,1,3,2>>`, adding another forwarding
  and extinction interleaving.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `unknown` | the bounded execution record does not match the current package records. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_execution` is `unknown`: the bounded execution record does not match the current package records.
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
<!-- tlacurator:gaps:end -->

## Source record

The source module follows `ChangRoberts.tla` in the official TLA+ Examples repository
at revision `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`. We rename generated
PlusCal labels `n0`/`n1` to behavior startup/receive control and exposes the
handled message as an action parameter; this does not change behavior.
Because TLC configuration files cannot directly assign a sequence literal,
the finite TLC configuration supplies four scalar identifier constants and requires the
public `Id` operator to assemble the active prefix. This is a configuration
encoding only; every observable transition still uses the source's `Id[n]`.

The primary paper describes highest-ID election. The pinned module
deliberately uses the dual comparison and elects the smallest initiating ID.
Scoring follows the module, and the prompt states that choice explicitly.

**References.**

- Ernest J. H. Chang and Rosemary Roberts, “An Improved Algorithm for
  Decentralized Extrema-Finding in Circular Configurations of Processes,”
  *Communications of the ACM* 22(5), 1979, 281–283,
  [DOI](https://doi.org/10.1145/359104.359108).
- Official TLA+ Examples
  [`chang_roberts`](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/chang_roberts),
  pinned revision `47b0e2c`, MIT license.
