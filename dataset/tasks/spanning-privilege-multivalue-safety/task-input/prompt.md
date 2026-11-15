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
`V5[p]` is proposer `p`'s current epoch. `V3[p]` is its most recent
proposed slot, when defined. `V2[p]` is the slot that its most recent
verification step learned, when defined. That slot holds a chosen value
marked with `p` and its epoch. Each partial map is a function whose domain is
the set of keys that have an entry.

Initially both slot maps and both partial proposer maps are the empty
function, and every proposer epoch is one.

## Communication

The model abstracts away network messages. Submitting a proposal adds a record
to one slot. A proposal step is disabled when the same proposal record is
already in the `V4` set for that slot. Learning is represented by reading `V1` and updating
`V2`. A real forwarded command and a negative reply are not modeled as
separate state; the source model already represents the possible follow-up
proposal or self-promotion behavior.

## Transitions

The consensus step for an uncommitted slot picks one pending proposal of that
slot by an unconstrained deterministic choice: the same proposal set always
yields the same proposal, and the step does not branch over proposals. It stores the proposal value permanently in `V1` at that
slot.

A self-promotion step applies while a proposer has no entry in `V2`.
It chooses any command and a bounded candidate slot from one through the
highest slot in the domain of `V4`. When `V4` is empty, the candidate slot is
one. The step is disabled unless the chosen slot is greater than the
existing `V3` entry of the proposer, when that entry exists. The preceding
slots are the slots from the greater of one and the chosen slot minus
`Gamma - 1`, up to the slot before the chosen slot. If every preceding slot
is committed and is neutral or marked with that proposer's current identity
and epoch, the step submits a command marked with that proposer and its
current epoch. An empty range of preceding slots satisfies this condition.
Otherwise, it submits a neutral command. This proposal does not exercise an
existing privilege, so its `"priv"` field is `FALSE`. The step sets the `V3` entry of the proposer to the
chosen slot.

A privileged-proposal step applies when a proposer has an entry in `V2`.
It proposes any command in the slot immediately after that proposer's
entry in `V3`. It marks the value with the proposer and its current epoch. Its
`"priv"` field is `TRUE`. The selected slot must be at most `MaxSlot` and no
more than `Gamma` past that proposer's entry in `V2`. The step sets the
`V3` entry of the proposer to the selected slot.

A chosen-proposal verification step applies only to a proposer that has an
entry in `V3`. That entry is its most recent proposed slot, and that slot
must be committed. The step examines the slots from the greater of the
proposer's `V2` entry plus one and the `V3` entry minus `Gamma - 1`, up to
the `V3` entry. When the proposer has no `V2` entry, use zero in place of it.
The step nondeterministically chooses any one examined slot whose committed
value has the proposer's identity and current epoch. It sets the `V2` entry
of the proposer to that slot. The step is disabled when no examined slot
qualifies.

A reset step models a fail-stop followed by restart, or voluntary privilege
yielding. It applies only to a proposer that has an entry in `V3`. It is
enabled only when the proposer's `V5` value plus one is at most `MaxTheta`,
and it is disabled otherwise. It removes the proposer from the domains of
`V3` and `V2`. It increments the proposer's epoch by one. Proposals and
committed values stay unchanged. A termination step is a stuttering marker. It is enabled when finite slot or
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
