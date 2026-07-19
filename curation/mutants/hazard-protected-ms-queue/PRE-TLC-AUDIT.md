# Hazard-protected MS queue exact-contract refreeze

Status: static preparation complete; executable evidence pending serialized
TLC release.

## Contract repair

Prompt version 1.1 publishes four executable aliases already represented by
the oracle:

- `Phases`, containing the sixteen exact quoted control strings;
- `Addr == Node \cup {None}`;
- `MaybeValue == Value \cup {None}`;
- `PopResult == Value \cup {Empty, None}`.

All twenty-six observable variable types are executable TLA+ expressions.
`chain` is typed as `Seq(Node)`; duplicate freedom remains a safety invariant
rather than an informal type modifier. The prompt distinguishes quoted phase
strings from the unquoted `None` and `Empty` model-value sentinels.

## Candidate properties

The hidden evaluator already checks composed FIFO/reclamation safety, progress
under explicit worker and scan fairness, candidate-Spec fairness, exact
fairness entailment, and three unfair variants. Two new configurations close
the required-property gap:

- `candidate-safety.cfg` executes candidate-authored `Safety` independently of
  `HiddenSafety`;
- `candidate-liveness.cfg` executes candidate-authored `Liveness` under
  candidate-authored `Spec`.

The fairness registry now contains five cases, adding the candidate-authored
Liveness property to the existing fair, unfair, no-scan, and no-worker cases.

## Frozen source evidence

- Oracle package digest before this task-only repair:
  `sha256:ef7f9f989a2bf7755893f443123bf93e84d59a4de2cc8f6f42b5eb5b21e42a44`.
- Trace declaration: 20 positive and 20 negative witnesses.
- Mutant declaration: 12 retained mutants.
- Rationale SHA-256:
  `993f9a9779a2e7b86087faf24dcf639365642f03df0dd3263cf135555f930658`.
- Fact-sheet SHA-256:
  `ee993ed18cead299f0abc62f6c237f1c16d72fad5ceeebba72517a91cf3e9427`.

The unchanged rationale retains the PODC 1996 queue DOI, TPDS 2004 hazard
pointer DOI, pinned OOPSLA 2023 mechanized artifact, and the why-selected
argument about cross-component FIFO, ABA, validation, and reclamation errors.

## Post-release plan

1. Run evaluator API/SANY validation and freeze the resulting task digest.
2. Score the direct oracle with one TLC worker.
3. Replay all 40 traces and refreeze all 12 retained-mutant witnesses.
4. Run controlled `Safety == FALSE` and `Liveness == FALSE` submissions and
   require isolated safety-only and liveness-only failures.
5. Re-audit all five fairness cases and document the projected-unfair
   auxiliary-state limitation if it remains.
6. Build and translate a genuine PlusCal golden or retain PlusCal parity as an
   explicit release blocker.

No Java, translator, SANY, TLC, API audit, Docker, or executable result is
claimed by this preparation note.
