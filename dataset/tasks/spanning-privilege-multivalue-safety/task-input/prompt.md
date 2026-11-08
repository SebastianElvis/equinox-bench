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

`V4` is a partial map from slots to sets of pending proposal records.
Each proposal is a record with fields `"val"` and `"priv"`. `"val"` holds
the proposed value. `"priv"` is a Boolean that says whether the proposal
exercised privilege. A value is a triple: command, proposer-or-`Null`, and
epoch-or-`Null`. `V1` is a partial map from slots to chosen values.
`V5[p]` is proposer `p`'s current epoch. `V3[p]` is its greatest
proposed slot, when defined, and `V2[p]` is its greatest learned slot
whose chosen value is marked with `p` and its current epoch.

Initially both slot maps and both partial proposer maps are empty, and every
proposer epoch is one.

## Communication

The model abstracts away network messages. Submitting a proposal adds a record
to one slot. Learning is represented by reading `V1` and updating
`V2`. A real forwarded command and a negative reply are not modeled as
separate state; the source model already represents the possible follow-up
proposal or self-promotion behavior.

## Transitions

The consensus step for an uncommitted slot picks one pending proposal of that
slot by an unconstrained deterministic choice: the same proposal set always
yields the same proposal, and the step does not branch over proposals. It stores the proposal value permanently in `V1` at that
slot.

A self-promotion step applies while a proposer has no learned privileged slot.
It chooses a bounded candidate slot no greater than the highest proposed slot.
When no proposal exists, it can instead choose any slot no greater than the
slot after the highest committed slot. If the preceding `Gamma - 1` slots are
committed and are neutral or marked with that proposer's current identity and
epoch, the step submits a command marked with that proposer. Otherwise, it
submits a neutral command. This proposal does not exercise an existing
privilege. The step advances `V3` for that proposer.

A privileged-proposal step applies when a proposer has a learned privileged
slot. It proposes a command in the slot immediately after that proposer's
entry in `V3`. It marks the value with the proposer and its current epoch. It
also records that the proposal exercised privilege. The selected slot must be
no more than `Gamma` past that proposer's entry in `V2`.

A chosen-proposal verification step examines the most recent proposed slot and
up to the preceding `Gamma - 1` slots. The most recent proposed slot must be
committed. If the step finds a committed value that has the proposer's identity
and current epoch after the last learned slot, it advances `V2` for that
proposer.

A reset step models a fail-stop followed by restart, or voluntary privilege
yielding. It applies only to a proposer that has an entry in `V3`. It removes
the proposer from `V3` and `V2`. It increments the proposer's epoch when the
next bounded epoch exists. Proposals and committed values stay unchanged. A
termination step is a stuttering marker. It is enabled when finite slot or
epoch exhaustion leaves no consensus, proposal, verification, or reset step
enabled. `Next` is the disjunction of these transitions.

## Faults

The reset step models proposer crash and recovery. It also models loss of
transient privilege knowledge. The abstract single-value consensus service
satisfies agreement and has no failure model. Message loss, Byzantine
behavior, and explicit negative acknowledgments are outside this model.

## Fairness

The behavior specification permits stuttering and adds no fairness condition.

## Properties

The type invariant checks all partial maps, proposal records, committed
triples, and bounded epochs. One separation property prevents distinct marked
proposers or epochs within the preceding `Gamma - 1` slots of a marked commit.
A singularity property allows at most one privileged proposal in a slot. A
learned-position property keeps privileged positions for distinct proposers
at least `Gamma` slots apart. A gap property prevents a run of `Gamma`
uncommitted slots before any committed slot beyond `Gamma`.

## Observable Interface

Expose exactly these required names and signatures.

- Constants: `Commands`, `Gamma`, `MaxSlot`, `MaxTheta`, `Null`, `Proposers`
- Variables: `V1`, `V2`, `V3`, `V4`, `V5`
- Actions: none
- Operators: `Init`, `Next`, `O1`, `O2`, `O3`

## Deliverables

Write an executable module named `Solution` in direct TLA+.
