# Dependency-sensitive leaderless commit exact-contract refreeze

Status: direct TLA+ contract refrozen and networkless Docker verified; genuine
PlusCal parity remains a release blocker.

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

## Executable refreeze

- Corrected pre-normalization task digest:
  `sha256:3a9944801b32a885d71df93f684746ffb08a5d8896a33c27fe4e455dd722d4fc`.
- Final normalized task digest:
  `sha256:2820645100593a4c8d11103650ace92d1fe14d3039db4329c351dd3eacda9438`.
- The direct oracle passes all ten mandatory gates both locally and in the
  digest-pinned, networkless evaluator image.
- All 42 traces pass: 20 positive and 22 negative.
- All 13 retained mutants are distinguished at the single corrected
  pre-normalization digest; the consolidated kill rate is 1.0.
- The seven liveness checks pass, covering the six declared fairness cases
  plus the exact candidate-fairness check.
- Controlled `Safety == FALSE` and `Liveness == FALSE` evaluations fail only
  their corresponding mandatory gates. The controls were temporary,
  byte-restored edits of a copied oracle; the retained mutant is unchanged.

The three public configurations now express `TypeOK` and `Safety` as separate
singular `INVARIANT` directives. This is TLC-equivalent to the previous
`INVARIANTS TypeOK Safety` line, but it lets the evaluator's refinement wrapper
strip both public invariants. Without that correction, a controlled false
candidate `Safety` also contaminated the over-specification diagnostic.

## Remaining blocker

No genuine PlusCal package or executable `--algorithm`/`--fair algorithm`
source exists for this task. The ten required observable actions include
attribute-merging fast/slow resolution and higher-ballot recovery actions whose
atomic boundaries must remain exact. A PlusCal model cannot be claimed by
wrapping the direct TLA+ actions or by splitting those transitions into
additional visible steps. Release therefore remains blocked on authoring,
translating, and replaying a genuine exact-action PlusCal realization through
the same 42 traces, 13 mutants, and pinned Docker evaluator.
