# Byzantine broadcast source audit

## Source identity

The executable source is the official TLA+ Examples `bcastByz` specification,
pinned at commit
[`47b0e2cc0268836b89f5ce451f38e5df5f1cf773`](https://github.com/tlaplus/Examples/tree/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/bcastByz).
Its authors are Thanh Hai Tran, Igor Konnov, and Josef Widder. The artifact
states that it models the one-round asynchronous reliable-broadcast primitive
of Srikanth and Toueg, Figure 7.

Primary literature:

- T. K. Srikanth and Sam Toueg, “Simulating Authenticated Broadcasts to
  Derive Simple Fault-Tolerant Algorithms,” *Distributed Computing* 2(2),
  80–94, 1987.
  [DOI](https://doi.org/10.1007/BF01667080) ·
  [public PDF](https://cseweb.ucsd.edu/classes/wi09/cse223a/srikanthTouegNew.pdf)
- Annu John, Igor Konnov, Ulrich Schmid, Helmut Veith, and Josef Widder,
  “Counter Attack on Byzantine Generals: Parameterized Model Checking of
  Fault-tolerant Distributed Algorithms,” *FMCAD 2013*.
  [arXiv](https://arxiv.org/abs/1210.3846) ·
  [DOI](https://doi.org/10.1109/FMCAD.2013.6679411)

## Audited operational semantics

There are `N` authenticated identities and at most `T` Byzantine identities,
with `N > 3*T`. A designated transmitter may be correct or Byzantine.

The benchmark makes the artifact's implicit initial-message abstraction
operational:

1. The transmitter performs one initial dissemination. A correct transmitter
   reaches every correct identity; a Byzantine transmitter may select any
   correct-recipient subset.
2. A correct identity sends its one authenticated `ECHO` after receiving the
   initial message or after receiving `N-2*T` distinct echoes.
3. It delivers after receiving `N-T` distinct echoes.
4. A Byzantine identity may equivocate by exposing its own echo to some
   correct recipients and withholding it from others, but cannot forge a
   correct identity.
5. Correct echoes remain available for every correct recipient. Weak fairness
   of correct sends, correct-to-correct receipt, and enabled delivery yields
   correct-sender validity and relay.

The two thresholds must remain distinct. Under `N > 3*T`, `N-2*T > T`, so a
relay threshold cannot be fabricated entirely by Byzantine identities. The
`N-T` delivery threshold guarantees enough correct support for relay to all
correct participants.

## Property boundary

- **Unforgeability/safety:** without an initial message reaching any correct
  identity, Byzantine identities alone cannot cause correct delivery.
- **Correct-sender validity:** if the transmitter is correct, every correct
  identity eventually delivers, conditional on reliable/fair scheduling of
  correct communication and local enabled actions.
- **Relay:** if one correct identity delivers, every correct identity
  eventually delivers under the same fairness assumptions.
- **Faulty sender:** termination is not unconditional. A Byzantine transmitter
  may send to nobody, and Byzantine echo delivery is not fair.

## Finite scopes

- Small: `N=4`, `T=1`, one Byzantine identity, correct transmitter.
- Medium: `N=4`, `T=1`, one Byzantine identity, Byzantine transmitter.
- Edge: `N=1`, `T=0`, correct transmitter.

These scopes separately exercise correct-sender progress, selective faulty
initial dissemination, equivocation, both threshold boundaries, and the
zero-fault collapse.

## Rights

The pinned TLA+ artifact is MIT-licensed by the TLA+ project. The benchmark
prompt, evaluator, traces, mutants, and independently authored oracle are
Apache-2.0 project material. The two papers are retained for research review
with source and publisher metadata; their copyright is not relicensed.

