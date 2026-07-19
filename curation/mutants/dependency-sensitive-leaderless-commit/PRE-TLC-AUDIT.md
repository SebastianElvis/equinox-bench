# Dependency-sensitive leaderless commit exact-contract refreeze

Status: static preparation complete; executable evidence pending serialized
TLC release.

## Contract repair

Prompt version 1.1 publishes the exact aliases already used by the oracle:

- `Status == {"idle", "preaccepted", "accepted", "committed"}`;
- `Phase == Status \cup {"preparing"}`;
- `MaybeCommand == Command \cup {NoCommand}`.

All thirteen observable variable types are now executable TLA+ expressions.
The prose distinguishes quoted phase strings from the unquoted `NoCommand`
model-value sentinel.

## Candidate properties

The hidden evaluator already checks safety, decision and dissemination
progress, exact required fairness, and four missing-fairness variants. Two
new configurations close the public-property gap:

- `candidate-safety.cfg` executes candidate-authored `Safety` independently of
  `HiddenSafety`;
- `candidate-liveness.cfg` executes candidate-authored `Liveness` under
  candidate-authored `Spec`.

The fairness case registry now contains six cases: candidate Liveness,
candidate Spec progress, and the existing unfair/no-resolve/no-accept/no-learn
distinguishing cases.

## Frozen source evidence

- Oracle package digest before this task-only repair:
  `sha256:ac9066874605827104713f024b1468913988eefa10ceb17e94281c220eff6f4b`.
- Trace declaration: 20 positive and 22 negative witnesses.
- Mutant declaration: 13 retained mutants.
- Rationale SHA-256:
  `e5cca8a0f2d6c48643e9ab59ac092a5d6c4d9a0bef42907e680fe77b877268a9`.
- Fact-sheet SHA-256:
  `d9893cba8f2fc071c399bcba4ab4177b2caf3478e95d314447ae0886a1f48a2b`.

The rationale retains the paper DOI, author PDF, pinned upstream artifact,
license, TLA+ Examples index, later recovery critique, and the explanation of
why dependency/sequence reconciliation and bounded recovery make the task an
expert discriminator.

## Post-release plan

1. Run evaluator API/SANY validation and freeze the resulting task digest.
2. Score the direct oracle with one TLC worker.
3. Replay all 42 traces and refreeze all 13 retained-mutant witnesses.
4. Run controlled `Safety == FALSE` and `Liveness == FALSE` submissions and
   require isolated safety-only and liveness-only failures.
5. Re-audit all six fairness cases and record the projected-unfair
   auxiliary-state limitation if it remains.
6. Build and translate a genuine PlusCal golden or retain PlusCal parity as an
   explicit release blocker.

No Java, translator, SANY, TLC, API audit, Docker, or executable result is
claimed by this preparation note.
