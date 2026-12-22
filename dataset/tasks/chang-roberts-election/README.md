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

The public task description in `task-input/prompt.md` defines the
required behavior. The candidate must implement the observable
interface in `task-input/interface.yaml`.

The source adapter maps `Start` to `n0`, `Handle` to `n1`, and
`Safety` to `Correctness`. The candidate and the source use the
same observable variables and control locations.

Each receive action selects one pending identifier internally.
The candidate must preserve this atomic step.

**Behavior discriminators.**

- startup sends only for initiators;
- sent identifiers go to the successor, never the sender;
- lost nodes forward every received identifier;
- the pinned module elects the smallest initiating identifier;
- a winner appears only after its own identifier completes the ring;
- liveness requires at least one initiator and per-node weak fairness.

**Scope and assumptions.**

The pinned model assigns each node an identifier equal to its
position in the ring.

- The edge configuration uses one node.
- The small configuration uses three nodes.
- The medium configuration uses four nodes.

The behavior comparison uses the three-node configuration from
the pinned source. The edge and medium configurations provide
additional public checks.

**Fairness and liveness.**

The source applies weak fairness to the complete step relation
of each node. It does not assume strong fairness or fairness
for individual messages.

Each node can execute its initial send step only once. Weak
fairness ensures that each continuously enabled initial step
eventually occurs.

If at least one node initiates the election, the smallest
initiating identifier cannot be discarded by another node.
Each larger identifier can travel only a finite distance before
a smaller candidate discards it. No node can generate a new
identifier after its initial step.

Thus, competing messages cannot indefinitely prevent a node
from processing the smallest initiating identifier. Weak fairness
allows this identifier to traverse the ring and return to its
initiator, which then wins the election.

The source liveness property requires a winner only when at
least one node initially participates. No stronger fairness
assumption is necessary for this property under the stated model.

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

The task uses `MCChangRoberts.tla` and `ChangRoberts.tla` from the
official TLA+ Examples repository at revision
`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`.

The model assigns each node an identifier equal to its position.
The behavior configuration uses `N = 3`, as specified in the
upstream model configuration.

The public interface uses descriptive action names. The source
adapter maps these names to the corresponding source actions.
The task preserves the source transition relation, observable
state, and fairness assumptions.

The original paper describes highest-identifier election.
The pinned specification uses the opposite comparison and elects
the smallest initiating identifier. The task follows the pinned
specification.

**References.**

- Ernest J. H. Chang and Rosemary Roberts, “An Improved Algorithm for
  Decentralized Extrema-Finding in Circular Configurations of Processes,”
  *Communications of the ACM* 22(5), 1979, 281–283,
  [DOI](https://doi.org/10.1145/359104.359108).
- Official TLA+ Examples
  [`chang_roberts`](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/chang_roberts),
  pinned revision `47b0e2c`, MIT license.
