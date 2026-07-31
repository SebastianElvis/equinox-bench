# Verified numbers for the clean evaluation

The final audit is `clean-evaluation-audit.json`. It validates the counts,
identities, submission digests, evaluator image, controls, process evidence,
and derived findings against the public 192-run matrix.

## Dataset

- 207 committed task packages.
- `source_record`: 201 satisfied and 6 unknown.
- `bounded_execution`: 97 satisfied and 110 not satisfied.
- `task_definition`: 81 satisfied and 126 unknown.
- 34 packages satisfy all three properties.
- 16 packages contain every private input and alias map needed for scoring.

## Clean run matrix

- 4 agent and model configurations x 16 tasks x 3 attempts = 192 runs.
- All 192 runs are eligible final generation records.
- All 192 official outcomes are settled.
- 178 submissions reach scoring. 14 invalid submissions reach no check.
- 98 runs pass all mandatory checks.
- Zero final run records contain an evaluator infrastructure error.
- Two failed provider attempts have privacy-safe retry records and do not enter
  the official matrix.
- The final evaluator image is
  `sha256:7ca5473b4ccdea6a9a35f36a7ac69c5a2eeec8647dddea07f7b9650f8e15e0b5`.

## Per-model outcomes

| Model | Runs | Passes | Rate | Task-clustered range |
|---|---:|---:|---:|---:|
| `gpt-5.6-sol` | 48 | 28 | 58.3% | 31.2%--81.2% |
| `claude-opus-5` | 48 | 25 | 52.1% | 31.2%--75.0% |
| `gpt-5.6-terra` | 48 | 25 | 52.1% | 31.2%--75.0% |
| `claude-sonnet-5` | 48 | 20 | 41.7% | 18.8%--62.5% |

The ranges overlap. The paper describes these configurations and does not rank
them.

## Cumulative check survival

| Model | Package | Execution | Multiple state | Required | Extra |
|---|---:|---:|---:|---:|---:|
| `claude-opus-5` | 40 | 39 | 39 | 28 | 25 |
| `claude-sonnet-5` | 41 | 41 | 41 | 23 | 20 |
| `gpt-5.6-sol` | 48 | 48 | 48 | 37 | 28 |
| `gpt-5.6-terra` | 48 | 48 | 48 | 32 | 25 |
| Total | 177 | 176 | 176 | 120 | 98 |

## Failure directions

- 98 pass every check.
- 22 fail extra behavior only.
- 56 pass the first three checks and fail both behavior directions.
- 1 fails execution and also fails both completed behavior comparisons.
- 1 fails package build. Its later failure markers record zero behavior
  comparisons.
- 14 reach no check.
- Behavior comparison runs for 177 build-valid packages.
- 98 completed comparisons agree and 79 disagree.
- All 79 disagreements admit extra behavior. 57 also omit required behavior.
- No completed comparison fails required behavior alone.

## Task composition

- Official TLA+ examples: 64/72, or 88.9%.
- Results after exclusion of the official TLA+ examples: 34/120, or 28.3%.
- At most four observable variables: 88/108, or 81.5%.
- At least five observable variables: 10/84, or 11.9%.
- 2 tasks pass every attempt, 6 pass none, and 8 are mixed.

These task properties vary together. The comparisons do not identify source
recognition or interface size as a cause.

## Three-attempt stability

- All 64 model and task pairs contain three attempts.
- 28 pass all three attempts.
- 28 fail all three attempts.
- 8 are mixed.
- Observed pass@3 is 36/64, or 56.25%.

## Controls and process coverage

- 16/16 source-derived positive controls pass both behavior directions.
- 32/32 omitted-behavior and extra-behavior controls are detected.
- 191/192 event traces are complete.
- One Terra trace for `kame-orphan-chain-adoption`, attempt 1, contains two
  malformed event records. Its exact submission and official result remain
  valid. Process-feature contrasts exclude it.
