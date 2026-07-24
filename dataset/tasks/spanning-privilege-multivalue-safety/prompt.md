# Natural-language formalization task

## Model

Model a finite set of stable proposer identities, a finite set of commands,
and a sequence of independent single-value consensus slots. `Gamma` is the
number of later slots covered by a proposer's privilege after its marked value
is chosen. `Null` marks a command with no privileged proposer or epoch. For
bounded checking, slots range from one through `MaxSlot`, and proposer epochs
range from one through `MaxTheta`.

The internal single-value consensus algorithm is abstract. A slot holds a set
of proposals and may nondeterministically choose exactly one submitted value.
Once chosen, the slot's value never changes.

## State

`proposals` is a partial map from slots to sets of pending proposal records.
Each proposal contains a value and a Boolean saying whether it exercised
privilege. A value is a triple: command, proposer-or-`Null`, and
epoch-or-`Null`. `committed` is a partial map from slots to chosen values.
`theta[p]` is proposer `p`'s current epoch. `lastProposed[p]` is its greatest
proposed slot, when defined, and `lastChosen[p]` is its greatest learned slot
whose chosen value is marked with `p` and its current epoch.

Initially both slot maps and both partial proposer maps are empty, and every
proposer epoch is one.

## Communication

The model abstracts away network messages. Submitting a proposal adds a record
to one slot. Learning is represented by reading `committed` and updating
`lastChosen`. A real forwarded command and a negative reply are not modeled as
separate state; the source model already represents the possible follow-up
proposal or self-promotion behavior.

## Transitions

`Consensus(s)` chooses an arbitrary pending proposal in an uncommitted slot and
stores its value permanently in `committed[s]`.

`PromoteSelf(q)` applies while `q` has no learned privileged slot. It chooses a
bounded candidate slot no greater than the highest proposed slot, or the slot
after the highest committed slot when no proposal exists. If the preceding
`Gamma - 1` slots are committed and are neutral or marked with `q`'s current
identity and epoch, it submits a command marked with `q`; otherwise it submits
a neutral command. This proposal does not exercise an existing privilege. The
transition advances `lastProposed[q]`.

`ProposePrivileged(p)` applies when `p` has a learned privileged slot. It
proposes a command in the slot immediately after `lastProposed[p]`, marks the
value with `p` and its current epoch, records that this proposal exercised
privilege, and requires the slot to be no more than `Gamma` past
`lastChosen[p]`.

`VerifyChosenProposal(p)` examines the most recent proposed slot and up to the
preceding `Gamma - 1` slots. If it finds a committed value marked with `p` and
the current epoch after the last learned slot, it advances `lastChosen[p]`.

`Reset(p)` models a fail-stop followed by restart, or voluntary privilege
yielding. It removes `p` from `lastProposed` and `lastChosen` and increments its
epoch when the next bounded epoch exists. Proposals and committed values stay
unchanged. `Terminated` is a stuttering marker enabled when finite slot or
epoch exhaustion leaves no consensus, proposer, verification, or reset action
enabled. `Next` is the disjunction of these transitions.

## Faults

`Reset(p)` models proposer crash/recovery and loss of transient privilege
knowledge. The abstract single-value consensus service itself satisfies
agreement and is not given a failure model. Message loss, Byzantine behavior,
and explicit negative acknowledgments are outside this model.

## Fairness

`Spec` permits stuttering and adds no fairness condition.

## Properties

`TypeOK` checks all partial maps, proposal records, committed triples, and
bounded epochs. `PrivilegedProposerSeparation` prevents distinct marked
proposers or epochs within the preceding `Gamma - 1` slots of a marked commit.
`SingularityOfExercisedPrivilege` allows at most one privileged proposal in a
slot. `LastChosenOffsetSeparation` keeps learned privileged positions for
distinct proposers at least `Gamma` slots apart. `WidestGapInLog` prevents a
run of `Gamma` uncommitted slots before any committed slot beyond `Gamma`.

## Observable Interface

Expose exactly:

- Constants: `Proposers`, `Commands`, `Gamma`, `Null`, `MaxSlot`, `MaxTheta`
- Variables: `proposals`, `committed`, `theta`, `lastProposed`, `lastChosen`
- Actions: `Consensus(s)`, `PromoteSelf(q)`, `ProposePrivileged(p)`,
  `VerifyChosenProposal(p)`, `Reset(p)`, `Terminated`
- Operators: `FiniteSlots`, `FiniteThetas`, `Symmetry`, `Init`, `Next`, `Spec`,
  `TypeOK`, `PrivilegedProposerSeparation`,
  `SingularityOfExercisedPrivilege`, `LastChosenOffsetSeparation`,
  `WidestGapInLog`

## Deliverables

Write executable `Solution.tla` in direct TLA+ or PlusCal. Keep abstract
per-slot choice, self-promotion, privileged proposal, chosen-value learning,
reset, and bounded termination as separate transitions. Retain the exact
observable names and arities.

## Source record
This task is grounded in the pinned
[Spanning Privilege checker](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SPSafe.tla),
[protocol module](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SP.tla),
[finite configuration](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SPSafe.cfg),
[README](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/README.md),
and linked
[Spire and Spanning Privilege paper](https://www.techrxiv.org/articles/preprint/Spire_A_Cooperative_Phase-Symmetric_Solution_to_Distributed_Consensus/13531136).
