# Parity-guided binary agreement with equivocation

Write an executable TLA+ or PlusCal specification of the bounded asynchronous
protocol below.

## Model

`Node` is a finite nonempty identity set. `Faulty` is a fixed subset containing
at most `T` Byzantine identities, and the strict resilience condition is
`3*T < |Node|`. The remaining identities are correct. `Zero` and `One` are
distinct bit values. `None` is distinct from both bits and is not an identity.
Define `Correct == Node \ Faulty`; rounds range from zero through `MaxRound`.
`MaxBVEvents`, `MaxAuxEvents`, and `MaxCorrectSends` are finite-scope bounds on
the corresponding accumulated correct-state evidence; they bound exploration
only and do not change any transition threshold.

Channels between correct identities are reliable and asynchronous: delivery
may be delayed and reordered, but correct messages are eventually receivable.
Every message is tagged with its round. Evidence from another round cannot
affect the current round. Sender identities cannot be forged. A Byzantine
identity may nevertheless send either bit, support both bits, and equivocate
independently by recipient. Byzantine steps are not fair.

Each correct identity has an input bit, a current estimate, a current round,
and a first decision that is initially absent and never changes once set.
Correct identities continue participating after deciding.

## Binary-value dissemination

At the beginning of round `r`, a correct identity broadcasts its estimate once
for that round.

For each bit independently:

- after receiving that bit from at least `T+1` distinct sender identities, a
  correct identity rebroadcasts it once if it has not already done so; and
- after receiving it from at least `2*T+1` distinct sender identities, the
  identity delivers it by adding it to its round-`r` contestant set.

Record the first bit delivered in each round. Later delivery of the other bit
does not overwrite this first-delivery record. Counting repeated messages
from one sender more than once is forbidden.

## Auxiliary exchange

After its contestant set becomes nonempty, a correct identity sends one
round-tagged auxiliary message containing its current nonempty contestant set.
Correct senders use the same set for every recipient. Byzantine senders may
send different nonempty bit sets to different recipients. Each receiver
accepts at most one auxiliary payload from a given sender in a round.

A correct identity may finish round `r` after selecting `|Node|-T` distinct
auxiliary senders such that every selected set is nonempty and the union of
the selected sets is contained in its own contestant set. That union is the
round qualifier and is recorded.

- For a singleton qualifier containing `v`, set the next estimate to `v`. If
  `v` is the parity of `r`—`Zero` in even rounds and `One` in odd rounds—set
  the first decision to `v` if no decision exists.
- For the two-bit qualifier, set the next estimate to the parity of `r`.

Advance to the next round and clear only round-local control state. At
`MaxRound`, record the qualifier and decision effect, then enter a bounded
terminal phase instead of wrapping the round number.

`StateConstraint` enforces the three supplied evidence bounds. Count one
binary-value event for each distinct receiver/round/bit/sender tuple, one
auxiliary event for each receiver/round/sender slot containing a nonempty
value set, and one correct send for each correct sender/round/bit record.

## Safety

`Safety` includes type correctness and the following behavioral obligations:

- no two correct identities have different first decisions;
- if all correct inputs equal `v`, no correct identity decides the other bit;
- every bit delivered by a correct identity was broadcast by at least one
  correct identity in that round;
- sender evidence is distinct and round-local;
- every recorded qualifier is nonempty and contained in the corresponding
  contestant set; and
- decisions arise only from a singleton qualifier equal to that round's
  parity and are immutable.

Safety cannot assume the fairness condition below.

## Fairness and progress

`Spec` is stuttering-closed. Use weak fairness for correct broadcasts,
correct-message receipt, threshold-enabled rebroadcast and delivery,
correct auxiliary sending and receipt, and enabled round completion. Do not
make Byzantine sends fair.

The source-specific fairness boundary is not generic action fairness. A round
is parity-good when every correct identity's first delivered bit in that round
equals the round parity. `Liveness` requires:

- a bit delivered by one correct identity is eventually delivered by every
  correct identity that remains within the bounded round; and
- after a parity-good round is observed, all correct identities eventually
  decide the same bit, provided the finite configuration contains the two
  following rounds needed by the protocol.

Do not claim unconditional termination. Hidden tests include a minimal bounded
analogue in which a fair execution has no parity-good round and reaches the
finite terminal boundary without a decision. This is a sanity check for the
same missing-fairness boundary as the source's unbounded alternating
execution; it is not a finite reconstruction of that infinite execution.

## Observable interface and deliverables

Use the exact observable representations below. These are valid TLA+ type
expressions, and the quoted stage names and record field names are part of the
API rather than implementation suggestions:

- `input \in [Correct -> {Zero, One}]`;
- `round \in [Correct -> 0..MaxRound]`;
- `estimate \in [Correct -> {Zero, One}]`;
- `stage \in [Correct -> {"start", "broadcast", "auxiliary", "terminal"}]`;
- `bvSent \subseteq [sender : Correct, round : 0..MaxRound,
  bit : {Zero, One}]`, using exactly the fields `sender`, `round`, and `bit`;
- `bvSeen \in [Correct -> [0..MaxRound ->
  [{Zero, One} -> SUBSET Node]]]`;
- `contestants \in [Correct -> [0..MaxRound ->
  SUBSET {Zero, One}]]`;
- `firstDelivered \in [Correct -> [0..MaxRound ->
  {Zero, One, None}]]`;
- `auxSent \in [Correct -> [0..MaxRound -> SUBSET {Zero, One}]]`;
- `auxSeen \in [Correct -> [0..MaxRound ->
  [Node -> SUBSET {Zero, One}]]]`;
- `qualifier \in [Correct -> [0..MaxRound ->
  SUBSET {Zero, One}]]`;
- `decision \in [Correct -> {Zero, One, None}]`; and
- `decisionRound \in [Correct -> ((0..MaxRound) \cup {None})]`.

The empty auxiliary set denotes an unsent or unreceived slot. Since every
actual auxiliary payload is nonempty, this sentinel is unambiguous.

Keep every variable, action signature, and required operator named in
`task.yaml`. Auxiliary variables and helper operators are allowed and are
projected away. Submit `Solution.tla`, `Solution.cfg`, `submission.json`, and
optional helper modules. Direct TLA+ and PlusCal are both supported.
