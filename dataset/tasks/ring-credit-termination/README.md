# Ring credit termination detection

## Summary

Workers exchange application messages while a colored control token circulates
around a logical ring, accumulating sent-minus-received credit and detecting
global termination only after a clean passive round.

## Why selected

Termination detection combines local activity, messages in flight, conserved
credit, token epochs, and a global liveness conclusion. It is an expert
distributed-systems task whose subtlety comes from the relationship among
subprotocols rather than from a large state schema alone.

## Criteria

**Required behavior.**

The public task description in `task-input/prompt.md` defines the
required behavior. The candidate must implement the observable
interface in `task-input/interface.yaml`.

The source adapter preserves the five observable state variables,
including the complete token record with fields `pos`, `q`, and
`color`.

The public actions `StartRound`, `Send`, and `Receive` correspond
to the source actions `InitiateProbe`, `SendMsg`, and `RecvMsg`,
respectively.

The public safety operator corresponds to the source termination
detection invariant.

**Behavior discriminators.**

- The initial token position may be any worker in the ring.
- The initial token is black and carries zero credit.
- Sending selects a distinct receiver nondeterministically within
  the action.
- Sending and receiving update opposite sides of the message-credit
  accounting.
- Receiving activates the destination and colors it black.
- Token passage requires a passive nonzero worker.
- Token passage accumulates the worker's credit without resetting
  its local counter.
- An inconclusive probe starts a new round at the last worker.
- Detection requires the precise token, color, activity, and credit
  conditions at worker zero.

**Scope and assumptions.**

The public configurations use one, two, and three workers for the
edge, small, and medium scopes, respectively.

The behavior comparison uses the two-worker scope. Both sides of
the comparison retain the corresponding state constraint.

The finite state constraint preserves the source bounds on worker
counters, pending messages, and token credit. It is external to
the protocol specification.

The medium configuration allows 1,520,618 distinct states, matching
the observed state space of the three-worker source model.

**Fairness and liveness.**

The source applies weak fairness to the combined token protocol
action consisting of probe initiation and token passage. It makes
no fairness assumption about application actions.

The liveness property requires eventual detection after actual
termination. It does not require the application computation to
terminate.

After termination, every worker is passive and no application
messages remain in transit. Application actions are consequently
disabled. A token at a nonzero worker can advance toward worker
zero.

An inconclusive probe can initiate another round. Complete token
circulations clear remaining black worker colors and accumulate
the conserved message credit. Weak fairness of the combined token
protocol prevents indefinite stuttering while token progress
remains enabled.

A three-worker TLC run checked the original safety invariants,
the liveness property, and the termination-detection refinement
property under the unchanged fairness assumption.

TLC explored 1,520,618 distinct states and found no violation.

**Bounded execution configuration.**

The pinned source provides a four-worker configuration with
temporal checks and a three-worker configuration with the temporal
checks disabled.

The four-worker configuration did not complete within the
120-second diagnostic budget.

The curator configuration in `analysis/model/EWD998Bounded.cfg`
uses the existing three-worker source scope and restores both
temporal properties from the four-worker configuration.

It preserves the source state constraint, protocol specification,
safety invariants, and fairness assumptions.

The bounded-execution record describes this three-worker
configuration. It makes no claim about successful completion of
the four-worker configuration.

## Records

<!-- tlacurator:records:start -->
| Property | State | Explanation |
|---|---|---|
| `source_record` | `satisfied` | the pinned source, license, and imported file hashes are present. |
| `bounded_execution` | `satisfied` | the pinned source passed its recorded bounded execution. |
| `bounded_behavior_comparison` | `unknown` | a bounded behavior comparison is not recorded. |
| `task_definition` | `satisfied` | the prompt and observable interface are present. |
<!-- tlacurator:records:end -->

**Known gaps.**

<!-- tlacurator:gaps:start -->
- `bounded_behavior_comparison` is `unknown`: a bounded behavior comparison is not recorded.
<!-- tlacurator:gaps:end -->

## Source record

The task is adapted from the MIT-licensed EWD998 termination
detection example in the official TLA+ Examples repository.

The pinned source modules and both original model configurations
remain unchanged under `upstream/specifications/ewd998/`.

The imported community dependencies are recorded separately
under `upstream/external/community-modules/`.

The source revisions, imported file hashes, and curator
configuration hash are recorded in
`hidden-eval-data/manifest.yaml`.

**References.**

- [Official TLA+ EWD998 module](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998)
