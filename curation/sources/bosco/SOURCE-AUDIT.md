# Bosco source audit

## Identity and rights

The artifact is the official TLA+ Examples
[`bosco.tla`](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bosco/bosco.tla),
pinned at commit `47b0e2cc0268836b89f5ce451f38e5df5f1cf773`.
The repository is MIT-licensed. The module is attributed to Igor Konnov,
Thanh Hai Tran, and Josef Widder.

The primary source is Yee Jiun Song and Robbert van Renesse, “Bosco:
One-Step Byzantine Asynchronous Consensus,” DISC 2008, pages 438–450,
[DOI 10.1007/978-3-540-87779-0_30](https://doi.org/10.1007/978-3-540-87779-0_30).
The archived PDF is an author-hosted research copy and remains subject to
Springer copyright.

## System and adversary model

The paper uses a fully asynchronous reliable network. Correct-to-correct
messages may be delayed arbitrarily but are eventually delivered. Private
authenticated links prevent Byzantine identities from forging correct
senders. A strong network adversary observes message contents and controls
delivery order subject to eventual correct delivery. Up to `t` processors are
Byzantine and may collude or equivocate.

The official artifact represents binary values, fixes actual faults `F` with
`F <= T`, and allows each Byzantine identity to expose both binary vote
records to one receiver. Its response guard counts distinct identities, while
its value guards count vote records.

## Algorithm correspondence

Both sources use:

- a wait for votes from at least `N-T` distinct identities;
- an early-decision threshold strictly greater than `(N+3T)/2`;
- an estimate threshold strictly greater than `(N-T)/2`;
- priority for early decision over invoking the fallback; and
- retention of the local proposal when there is not exactly one qualifying
  estimate.

The benchmark replaces integer process ranges and aggregate receive steps
with explicit authenticated identities and single-record receive actions.
This exposes forgery, duplicate, and equivocation mistakes while preserving
the paper's thresholds.

## Artifact/paper divergence

The artifact has actions for one low-threshold value and for both values
meeting the threshold. It has no action for the possible even-parity case in
which `N-T` responses split evenly and neither value strictly exceeds half.
For example, `N=5,T=1` admits a two-two split. Algorithm 1 in the paper updates
the estimate only when exactly one value qualifies, so otherwise the existing
estimate is retained. The benchmark follows the paper and explicitly tests
this zero-qualifier case in its medium scope.

## Liveness boundary

The artifact has no fairness or temporal liveness property. The paper's VOTE
front end terminates because correct messages are eventually delivered and
local steps progress. End-to-end deterministic termination does not follow in
a fully asynchronous fault-prone system: Bosco delegates that obligation to
an underlying consensus protocol, which must introduce partial synchrony,
probabilistic termination, or another FLP-avoiding assumption.

The benchmark therefore makes only correct sends, correct-to-correct delivery,
and enabled local completion weakly fair. It scores front-end termination and
the conditional strong/weak one-step properties. It neither models nor scores
the later underlying-consensus decision.

## Excluded randomized variant

RS-Bosco uses repeated rounds and local random choices, has probabilistic
termination, and omits a proof in the paper. It is not represented by the
official artifact and is excluded from this task.
