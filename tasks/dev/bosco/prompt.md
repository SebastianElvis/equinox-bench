# Bosco consensus front end

## Model

`Node` is a finite nonempty set of authenticated process identities, `Faulty`
is a subset containing at most `T` identities, and `Value` contains exactly two
binary values. More than three times the fault bound must be strictly less than
the number of nodes. `None` is distinct from every node and value.

The supplied configurations interpret the members of `Node` and `Value`, and
the constant `None`, as TLC model values. Use the constant `None` itself as
the unset result; do not use the quoted TLA+ string `"None"`.

Communication is asynchronous and reliable between correct processes. A
Byzantine identity may send either binary value, or different values to
different receivers, but cannot forge a correct identity. A receiver counts
distinct sender identities when deciding whether enough processes responded.
A Byzantine sender may expose both binary vote records to the same receiver;
the sender still contributes only once to the response count.

This task models Bosco's initial VOTE stage, one-step decision, and estimate
passed to an abstract underlying consensus protocol. It does not model the
underlying protocol's later decision.

## State

The observable representation is part of the task contract:

- The correct-process domain is exactly `Node \ Faulty`.
- A vote is a TLA+ record with exactly two fields: `sender`, whose value is in
  `Node`, and `value`, whose value is in `Value`. Construct the record for
  arguments `s` and `v` as `[sender |-> s, value |-> v]`. Do not substitute a
  tuple, change either field name, or add a tag or other field.
- The four phase values are exactly the quoted TLA+ string literals
  `"propose"`, `"collect"`, `"early"`, and `"fallback"`. They are not TLC
  model values and may not be renamed.
- `proposal`, `phase`, `receivedVotes`, and `result` are total functions whose
  domain is exactly `Node \ Faulty`. `sentVotes` is a set of the exact vote
  records above, and each `receivedVotes[p]` is a set of those records.

- `proposal[p]` is correct process `p`'s immutable initial binary value.
- `phase[p]` is initially `propose`, then becomes `collect`, and terminates as
  either `early` or `fallback`.
- `sentVotes` contains the authenticated vote record broadcast by every
  correct process that left `propose`.
- `receivedVotes[p]` contains the vote records received by correct process
  `p`.
- `result[p]` is initially `None`. At a terminal process it contains either
  the early decision or the estimate supplied to underlying consensus.

All vote and receipt sets are initially empty.

## Thresholds

Let the response threshold be the number of nodes minus `T`.

The high threshold is the smallest integer strictly greater than half the sum
of the number of nodes and three times `T`. The low threshold is the smallest
integer strictly greater than half the difference between the number of nodes
and `T`.

Vote thresholds count vote records for one value. The response threshold
counts distinct sender identities across both values.

## Transitions

`SendVote(p)` applies only to a correct process in `propose`. It adds the vote
record carrying `proposal[p]` under `p`'s authenticated identity and changes
the process to `collect`.

`ReceiveVote(receiver, sender, value)` applies to a correct receiver in
`collect`. The record must not already be present. If `sender` is correct, it
must be that sender's previously sent proposal vote. A Byzantine sender may
selectively expose either binary value.

`EarlyDecide(p, value)` requires `p` to be collecting, to have responses from
at least the response threshold of distinct senders, and to have strictly more
than the high threshold's underlying half-expression worth of votes for
`value`. It changes `p` to `early` and stores `value`.

`EnterFallback(p, value)` has lower priority than early decision. It requires
the response threshold but no value may meet the high threshold. If exactly
one value meets the low threshold, that value is the fallback estimate.
Otherwise the estimate remains `proposal[p]`. It changes `p` to `fallback`
and stores the chosen estimate.

The last rule includes both the case where both binary values exceed the low
threshold and the parity case where neither does. The paper retains the
process's current estimate whenever there is not exactly one qualifying value.

`Next` consists exactly of existential instances of these four actions.
Stuttering is supplied by the temporal specification.

## Fairness and liveness

Use weak fairness separately for every correct process's `SendVote`, every
correct-to-correct `ReceiveVote` carrying the sender's actual proposal, every
`EarlyDecide` instance, and every `EnterFallback` instance. Byzantine votes
are not fair.

`Liveness` contains only properties of the modeled front end:

- every correct process eventually reaches `early` or `fallback`;
- when all correct proposals are identical and the number of nodes is greater
  than seven times the fault bound, every correct process eventually reaches
  `early`; and
- in the failure-free case, when all proposals are identical and the number
  of nodes is greater than five times the fault bound, every correct process
  eventually reaches `early`.

Do not claim deterministic end-to-end asynchronous consensus termination. The
paper obtains later termination only from an external underlying consensus
protocol, which must add partial synchrony, probabilistic termination, or
another assumption that avoids the deterministic asynchronous impossibility.

## Safety

`Safety` includes type correctness, authenticated receipts, phase/result
coherence, exact fast-path and fallback evidence, early-decision agreement,
compatibility between an early decision and every fallback estimate,
unanimity, and validity with respect to some process's initial value.

## Observable interface and bounds

Keep the exact observable variables, action signatures, and required operators
from `task.yaml`, including the record fields and quoted phase literals above.
The hidden evaluator constructs and inspects this published representation
directly. Auxiliary state is allowed. `StateConstraint` bounds the total
number of receipt records across correct receivers by `MaxReceipts`.

Submit `Solution.tla`, `Solution.cfg`, and `submission.json`. Direct TLA+ and
PlusCal are both supported.
