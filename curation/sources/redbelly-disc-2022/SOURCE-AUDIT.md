# Red Belly DBFT source audit

## Identity

- Title: *Holistic Verification of Blockchain Consensus*
- Authors: Nathalie Bertrand, Vincent Gramoli, Igor Konnov, Marijana Lazić,
  Pierre Tholoniat, and Josef Widder
- Venue: DISC 2022, LIPIcs volume 246, article 10
- DOI: https://doi.org/10.4230/LIPIcs.DISC.2022.10
- arXiv: https://arxiv.org/abs/2206.04489
- License: CC BY 4.0
- Local paper SHA-256: `9c66e652beb90890df54d8e3539db886a1591552d30157cde41677c62dd2de9f`

## Paper evidence and oracle basis

This task is paper-derived. No executable author artifact is pinned or claimed
as benchmark evidence; the local, hash-pinned CC BY paper is the authoritative
source, and the TLA+ oracle is newly authored. The paper derives disambiguated
threshold automata directly from the
pseudocode of a production blockchain's deterministic binary Byzantine
consensus. It verifies the inner binary-value broadcast and then uses its
properties to simplify and verify the outer decision loop.

Inner broadcast:

- a correct process initially broadcasts its input bit;
- after receiving a bit from `t+1` distinct senders, it rebroadcasts the bit at
  most once;
- after receiving a bit from `2t+1` distinct senders, it adds the bit to its
  local contestant set;
- at most `f <= t` Byzantine senders may contribute arbitrary messages to
  either bit's threshold.

The source checks justification, obligation, uniformity, and termination of
this primitive. The outer consensus loop broadcasts its estimate, waits for a
nonempty contestant set, broadcasts that set as an auxiliary message, and
waits for `n-t` distinct auxiliary senders whose nonempty values are contained
in its contestant set. A singleton qualifier becomes the new estimate and is
decided only when it equals the current round parity. A two-value qualifier
sets the next estimate to the round parity.

Safety—agreement and validity—does not depend on the source's fairness
assumption. Termination uses the precise condition that some broadcast
instance `r` is `(r mod 2)`-good: every correct process delivers the parity bit
first. Lemma 4 then makes every correct process start round `r+1` with that
estimate. Theorem 6 concludes termination under this fairness assumption.
Lemma 7 supplies a nonterminating execution without it.

## Proposed finite abstraction

Use four identities with one Byzantine identity for the main small model, a
five-identity/one-Byzantine medium configuration, and a singleton boundary
configuration that exhausts three rounds. A separate hidden robustness scope
uses three correct identities and no faults. The nontrivial four- and
five-identity exhaustive scopes use one round; the multi-round singleton and
targeted temporal scopes check round advancement, parity changes, immutable
decisions, and bounded termination without making the Byzantine state space
intractable. All messages remain round-tagged and correct identities may
advance asynchronously.

Expose correct-replica phases, estimates, first decisions, per-round
broadcast/rebroadcast/delivery state, contestant and qualifier sets,
round-tagged auxiliary messages, and explicit sender identities. Byzantine
actions may equivocate independently by recipient but may not forge a correct
sender.

The oracle should preserve the operational inner broadcast rather than expose
only the four derived properties. This is necessary to distinguish threshold,
sender-identity, equivocation, and first-delivery mutants. A second wrapper
may use the verified abstraction to cross-check the outer loop, but it must
not be the sole scorer.

The finite oracle records one nonempty Byzantine auxiliary payload per
sender/recipient/round. This is an observational abstraction of arbitrary
Byzantine AUX traffic, not a restriction to consistent Byzantine senders:
payloads remain independent across recipients and may be `{0}`, `{1}`, or
`{0,1}`. Since round completion counts each sender once and uses only the union
of the selected payloads, any relevant per-recipient contribution can be
represented by that one stored set.

The bounded `UniformDelivery` temporal predicate permits a receiver that has
advanced beyond the relevant round, or reached the terminal cutoff, to
discharge the observable obligation. This is deliberately weaker than the
paper's complete unbounded BV-Uniformity and BV-Termination contract. Targeted
four-identity scenarios separately exercise the source's parity-good
convergence argument without attempting exhaustive multi-round Byzantine
exploration.

## Initial distinguishing obligations

- rebroadcast after `t` rather than `t+1` distinct senders;
- deliver after `2t` rather than `2t+1` distinct senders;
- count duplicate messages from one sender;
- let Byzantine behavior contribute more than `f` identities;
- prohibit Byzantine equivocation and thereby over-strengthen the model;
- accept only `n-2t` auxiliary senders;
- omit the requirement that auxiliary values be nonempty and contained in the
  local contestant set;
- reuse an auxiliary message from another round;
- decide a singleton that differs from the round parity;
- choose a fixed bit rather than the parity for a two-value qualifier;
- overwrite a process's first decision in a later round; and
- replace parity-good broadcast fairness with generic action fairness.

Every retained mutant must have machine-generated distinguishing evidence.
The minimal bounded no-good-round case demonstrates that generic scheduler
fairness alone does not force a decision; it is an analogue of, not a finite
reconstruction of, the source's infinite alternating nontermination
execution.

## Rights and contamination

The CC BY paper may be retained and used to author a new oracle. No paper
pseudocode or threshold-automaton notation should appear in the scored prompt.
Replica, message, state, and action names must be anonymized, and a lexical
scan must check the prompt against the paper before freezing.

## Curation status

Source identity, rights, operational rules, paper-reported verified
properties, fairness boundary, finite oracle, prompt, traces, retained
mutants, and finite configurations are audited. Blind reconstruction,
lexical-leakage review, adjudication, and release signoff remain pending.

## Machine audit

The frozen benchmark package has digest
`sha256:6cff414a3d6bea5c9f0a5dbb98e4a72d7f4de6815c60a73659a98eb5ca71aae5`.
Direct TLA+ and equivalent PlusCal goldens both pass all ten gates using eight
TLC workers, evaluator source commit `164023f`, and networkless image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.
The oracle and PlusCal trace audits independently validate the same 26
positive and 22 negative traces. All 14 retained mutants have
machine-generated distinguishing evidence. Exact result hashes and
calibration details are recorded in
`curation/mutants/scored-005/MACHINE-AUDIT.md`.
