# Paper analysis: Holistic Verification of Blockchain Consensus

## Metadata

- Authors: Nathalie Bertrand, Vincent Gramoli, Igor Konnov, Marijana Lazić,
  Pierre Tholoniat, and Josef Widder
- Venue: DISC 2022
- DOI: https://doi.org/10.4230/LIPIcs.DISC.2022.10
- arXiv: https://arxiv.org/abs/2206.04489
- License: CC BY 4.0
- Local paper:
  `docs/related-work/2022-bertrand-et-al-holistic-redbelly-consensus-disc.pdf`
- Local SHA-256:
  `9c66e652beb90890df54d8e3539db886a1591552d30157cde41677c62dd2de9f`

## Problem statement

This task uses the hash-pinned paper as its source. No executable author
artifact is pinned; all benchmark TLA+ modules are newly authored.

The paper verifies the deterministic binary Byzantine consensus protocol used
by Red Belly Blockchain. Its contribution is holistic in the paper's precise
sense: begin with protocol pseudocode, derive an operational threshold
automaton for the inner binary-value broadcast and the outer round-based
decision procedure, model-check the inner component's temporal contract, then
use that proven contract to simplify and verify the composed consensus
algorithm.

This decomposition matters for benchmark construction. The naive composed
automaton timed out, while the verified inner contract made the outer model
tractable. An NL-to-TLA+ task should therefore retain enough of both layers to
test composition, but use bounded identities and rounds rather than merely
copy the paper's threshold-automaton reduction.

## System model

- Communication: reliable, fully connected, asynchronous point-to-point
  channels. Delivery delay is unbounded but finite.
- Scheduling: interleaving semantics; one process step at a time.
- Round discipline: communication-closed asynchronous rounds. Messages are
  tagged by round; older messages are discarded and future messages buffered.
- Failures: Byzantine processes may behave arbitrarily.
- Bound: the actual number of Byzantine processes is `f <= t`, with `t < n/3`.
- Authentication: sender identities are counted distinctly; a Byzantine
  process may equivocate but may not forge additional identities.
- Setup and cryptography: no PKI, signatures, trusted dealer, random oracle, or
  computational hardness assumption is used by the modeled binary protocol.
- Corruption timing: the threshold model fixes the number of faulty processes;
  it does not model mobile or adaptive identity corruption.
- Composition: standalone protocol verification through an operational inner
  component and a proven temporal interface used by the outer component.

## Construction overview

### Binary-value broadcast

Each correct process broadcasts its initial bit. A correct process that has
received a bit from `t+1` distinct senders rebroadcasts that bit once. Receipt
from `2t+1` distinct senders adds the bit to the process's contestant set.
Byzantine identities may contribute independently to either bit's threshold.

The paper verifies:

- justification: every delivered bit was broadcast by some correct process;
- obligation: `t+1` correct broadcasts of a bit eventually make every correct
  process deliver it;
- uniformity: delivery by one correct process eventually leads to delivery by
  every correct process; and
- termination: every correct process eventually has a nonempty contestant set.

### Outer consensus loop

In round `r`, a correct process broadcasts its estimate through binary-value
broadcast, waits for a nonempty contestant set, and broadcasts that set as an
auxiliary message. It waits for messages from `n-t` distinct senders whose
nonempty values are contained in its local contestant set.

- A singleton qualifier `{v}` sets the estimate to `v`; the process decides
  only if `v = r mod 2`.
- A two-bit qualifier sets the next estimate to `r mod 2`.
- A first decision is immutable even though a correct process may continue to
  help later rounds.

## Key results

The paper's central claims and proved statements relevant to the benchmark
are:

1. **Definition 3 (fairness):** “An infinite sequence of bv-broadcast
   executions is fair if there exists an r such that the rth execution is
   (r mod 2)-good.”
2. **Lemma 4:** “If the infinite sequence of bv-broadcast executions of
   Algorithm 1 is fair, with the rth execution being (r mod 2)-good, then all
   correct processes start round r+1 of Algorithm 1 with estimate r mod 2.”
3. **Theorem 6:** “Assuming fairness of the bv-broadcast, Algorithm 1
   terminates.”
4. **Lemma 7:** “Algorithm 1 does not terminate without fairness.”

Agreement and validity are verified without the fairness assumption.
Termination is not a consequence of generic action fairness: it requires the
specific existence of a parity-good broadcast round.

## Proof and verification technique

The inner broadcast is translated into a threshold automaton whose shared
counters record correct senders. Guards subtract the possible contribution of
the `f` Byzantine identities. Its four temporal properties are checked first.

For the outer algorithm, the inner automaton is replaced with a smaller gadget
that exposes those proven properties while preserving the ability of a process
to proceed after receiving only a nonempty subset of eventual deliveries.
Agreement and validity reduce to one-superround invariants. Termination reduces
to superround termination plus `Dec` and `Good` properties, together with the
existence of a parity-good broadcast round.

The threshold `t < n/3` is used in the broadcast thresholds and in the `n-t`
auxiliary quorum. The asynchronous model is essential to the unfair lasso and
to the need for the specialized fairness assumption.

## Complexity and reported verification results

The binary broadcast sends `O(n^2)` messages per invocation. Each correct
process may broadcast each bit at most once and sends an auxiliary message to
all processes once per round.

Using ByMC 2.4.4:

- BV justification: 5.61 seconds;
- BV obligation: 6.87 seconds;
- BV uniformity: 27.64 seconds;
- BV termination: 6.75 seconds;
- simplified outer safety/progress properties: approximately 4.1–4.7 seconds
  each; and
- the complete modular verification: less than 70 seconds.

The naive composed threshold automaton exceeded 24 hours per property and, in
the stronger experiment described in the introduction, did not prove safety
within three days on 64 cores.

## Strengths

- Major: the fairness boundary is explicit and accompanied by a concrete
  nontermination execution.
- Major: the inner/outer composition exposes several independently testable
  semantic interfaces rather than only a final agreement invariant.
- Major: parameterized verification covers all `n` and `f < n/3`, not one
  fixed deployment size.
- Minor: the CC BY paper gives a clear redistribution basis for task
  provenance.

## Weaknesses and benchmark risks

- Major: replacing the inner broadcast with only its temporal contract would
  make an NL-to-TLA+ benchmark too easy and would fail to test sender
  distinctness, Byzantine equivocation, and the two thresholds.
- Major: a bounded two-round model cannot prove the paper's unbounded
  termination theorem. It can test the parity-good witness and the unfair
  lasso, but its claims must remain explicitly bounded.
- Minor: the threshold automaton counts correct sends and folds arbitrary
  Byzantine messages into guards. A finite identity-level TLA+ oracle must
  preserve the same adversarial power without accidentally granting forged
  identities.
- Minor: the paper does not analyze adaptive or mobile corruptions, so the task
  must not imply them.

## Key definitions

- A broadcast instance is `v`-good when every correct process delivers `v`
  first.
- A sequence of broadcast instances is fair when some instance `r` is
  `(r mod 2)`-good.
- A contestant set contains bits delivered by binary-value broadcast.
- Favorites are round-tagged auxiliary sets received from distinct senders.
- Qualifiers are the union of `n-t` nonempty favorite sets that are each
  contained in the receiver's contestant set.

## Red flags checked

No proof-model mismatch was found for the benchmarked claims. The main
boundary is deliberate: deterministic termination is not proved under pure
asynchrony alone. The paper substitutes the precise parity-good fairness
condition and proves a nontermination lemma without it. The benchmark must
retain both sides rather than silently strengthen fairness.

## Relevance to TLA-AgentBench

- Problem definition: supplies an expert, multi-phase Byzantine consensus task
  with operational inner and outer subprotocols.
- Formalization: provides exact thresholds, round-tagging rules, safety
  predicates, and a non-generic fairness contract.
- Negative result: Lemma 7 yields a source-backed lasso that should reject
  specifications claiming unconditional termination.
- Contamination resistance: a new identity-level TLA+ oracle can differ
  structurally from the public threshold automaton while remaining
  source-auditable.
