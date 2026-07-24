# Natural-language formalization task

## Model

Model the Byzantine-fault-tolerant consensus core of Evolv-BFT as a bounded
Chained HotStuff-style protocol. There are `N` numbered nodes, the last `F`
of which are Byzantine, views from zero through `VIEWS`, and at most
`MAX_BLOCKS` blocks. Require no additional environmental assumptions in the
module; the finite checker configuration supplies `N = 4`, `F = 1`, two
non-genesis views, and two blocks.

The quorum size is `2*F + 1`. The fast path instead requires nine tenths of
all nodes, rounded down.

## State

For every node, track its current view, highest locked quorum certificate,
highest commit certificate, and set of decided view numbers. A certificate
records a view and a node. Globally track the finite set of blocks, the set of
voters in every view, the set of nodes that timed out in every view, and the
set of views with a timeout certificate.

A block records its own view together with its parent and justified-certificate
views. Initially every node is in view one, both certificate maps contain the
genesis certificate, the only block is the genesis block, and all vote,
decision, timeout, and timeout-certificate sets are empty.

## Communication

Abstract communication through the shared block, vote, timeout, and timeout-
certificate collections. Blocks and votes are only added, never removed.
Quorum certificates are represented by vote counts rather than as separate
messages, and timeout certificates are represented by their certified views.

## Transitions

- A proposal by an honest leader is allowed only at that leader's current
  view, before a timeout certificate for that view exists, and while the block
  bound has not been reached. It extends a block at the leader's locked view.
- An honest node votes at most once in its current view, before a timeout
  certificate exists, and only for a block whose certificate is newer than
  its lock or whose parent is exactly its locked view.
- Once a view has a quorum, an honest node may advance its lock to that view.
  A three-view parent chain with quorums at all three views permits the first
  view to be committed. A two-view parent chain whose second view meets the
  fast-path threshold permits the second view to be committed. Each commit
  adds the decision and raises the node's lock if necessary.
- A node may time out its current non-genesis view only when that view has no
  proposal. A quorum of timeouts forms a timeout certificate. Honest nodes
  may then advance individually, or all honest nodes at a common certified
  view may advance together.
- After a quorum forms at its current view, an honest node may advance to the
  next view and raise its lock. An honest node may also synchronize its lock
  to the maximum lock view held by any honest node.

## Faults

A Byzantine node may create any bounded block whose view, parent view, and
certificate view are within the modeled view range. It may vote in any
non-genesis view without the honest-node safety check. Byzantine actions do
not directly change honest-node locks, commits, decisions, or views.

## Fairness

`Next` is the disjunction of all honest and Byzantine transitions. `Spec`
starts in `Init`, permits stuttering over the complete state tuple, and adds
weak fairness for `Next`.

## Properties

Expose three invariants. `HonestSafety` says that whenever two honest nodes'
decision sets overlap, one set is contained in the other.
`HonestLockMonotonicity` says every honest node's locked-certificate view is
at least its committed-certificate view. `HonestCommitPrefix` compares every
pair of decisions at honest nodes and requires the earlier view to occur in
the other node's decisions or the later view to occur in the first node's
decisions. Also expose `Liveness`, which says that eventually some honest node
has a nonempty decision set.

## Observable Interface

Expose the following names exactly:

- Constants: `N`, `F`, `VIEWS`, `MAX_BLOCKS`
- Variables: `view`, `lockedQC`, `commitQC`, `blocks`, `votes`, `decided`,
  `timeouts`, `tcs`
- Required sets and thresholds: `Nodes`, `ByzNodes`, `HonestNodes`,
  `QuorumSize`, `ViewSet`, `FastPathThreshold`
- Required actions and behavior: `Init`, `HonestPropose`, `SyncQC`,
  `HonestVote`, `UpdateLock`, `Commit3Chain`, `FastCommit2Chain`, `Timeout`,
  `FormTC`, `ViewChange`, `SyncViewChange`, `AdvanceAfterQC`, `ByzPropose`,
  `ByzVote`, `Next`, `Spec`
- Required properties: `HonestSafety`, `HonestLockMonotonicity`,
  `HonestCommitPrefix`, `Liveness`

Names are exact. Helper operators may be added.

## Deliverables

Write an executable module named `Solution` in direct TLA+ or PlusCal that
implements this model and supports the stated finite configuration and
invariant checks.

## Source record
This prompt paraphrases the pinned
[Byzantine Evolv-BFT module](https://github.com/LeaveSHY/Evolv-BFT-Artifact/blob/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0/tla/EvolvbftByzantine.tla),
its original
[mini TLC configuration](https://github.com/LeaveSHY/Evolv-BFT-Artifact/blob/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0/tla/EvolvbftByzantine_mini.cfg),
and the repository's pinned
[formal-verification overview](https://github.com/LeaveSHY/Evolv-BFT-Artifact/blob/6847f6fc062c0c9f05bb2d173d8c0b23c92941a0/README.md).
