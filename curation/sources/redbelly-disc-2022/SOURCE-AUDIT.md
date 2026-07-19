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

## Oracle evidence

The paper derives disambiguated threshold automata directly from the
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

Use four replicas with one Byzantine identity for the main small model, plus a
three-replica no-fault edge configuration and a five-replica medium
configuration. Bound rounds to two superrounds while keeping round-tagged
messages and allowing correct replicas to advance asynchronously.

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

Every retained mutant must have a machine-generated projected distinguishing
trace. At least one lasso must demonstrate the source's nontermination
scenario without the parity-good fairness case.

## Rights and contamination

The CC BY paper may be retained and used to author a new oracle. No paper
pseudocode or threshold-automaton notation should appear in the scored prompt.
Replica, message, state, and action names must be anonymized, and a lexical
scan must check the prompt against the paper before freezing.

## Curation status

Source identity, rights, operational rules, verified properties, and fairness
boundary are audited. The task remains a candidate until its independent
oracle, prompt, traces, mutants, finite configurations, source/model review,
and blind reconstruction are complete.
