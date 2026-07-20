# Recoverable atomic commit refreeze

## Result

The exact prompt-version 1.1 contract is machine-audited at normalized task
digest
`sha256:e54fa93a50715f6d14245af18cb3800ac1c888cc5039df85e0d545f1b5385cd9`.
The direct TLA+ oracle and genuinely translated PlusCal implementation each
pass all ten mandatory gates locally and in the pinned networkless evaluator.
All four scores report 61,483 aggregate distinct TLC states.

The direct submission digest is
`sha256:5b579cae3280e49593d92be2d1eed02c0b9ed7cbeee7441f65cffe0e75eddb25`;
the translated PlusCal submission digest is
`sha256:039479685b026e49efb6023cd6e6a6287c3cf4dbf535f4f0422afae453b3d816`.

## Evidence

- Contract lint: 10 type aliases and 12 observable variables, zero issues.
- Private task validation: pass.
- Evaluator API isolation: 14 generated configurations, pass.
- Trace audit: 20 positive and 20 negative witnesses, 40/40 validated.
- Mutant audit: 12/12 retained mutants killed at the common
  pre-normalization digest
  `sha256:5c40c59f726432bdeca49c573ac4c2e215bc5d25a514c62124bb38f6f76e8fe2`.
- Fairness/liveness: fair termination succeeds; unfair stuttering, omitted
  report fairness, and omitted application fairness produce the expected
  temporal counterexamples.
- Candidate-property isolation: `Safety == FALSE` fails only `safety`;
  `Liveness == FALSE` fails only `liveness`.

Canonical artifacts:

- `trace-audit-refreeze.json`
- `audit-refreeze.json`
- `direct-final-score.json`
- `direct-docker-score.json`
- `pluscal-refreeze-score.json`
- `pluscal-docker-score.json`
- `safety-false-score.json`
- `liveness-false-score.json`

The older `audit.json`, `trace-audit.json`, and prompt-version 1.0 evidence are
historical only.

## PlusCal construction

The PlusCal source models each public transition as one atomic loop action.
Strong fairness is generated for `ReportState` and `Promote`, weak fairness
for voting, deciding, announcing, applying, and recovery, and no fairness for
bounded crash choice. Transparent wrappers project generated tuple process
identifiers onto the exact ten evaluator-visible action signatures. The source
was translated by PlusCal 1.11 inside the pinned image:

```sh
docker run --rm --network none --read-only \
  --tmpfs /tmp:rw,nosuid,nodev,size=64m --user 10001:10001 \
  -v "$PWD:/work:rw" -w /work --entrypoint java \
  tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  -cp /opt/tla/tla2tools.jar pcal.trans -nocfg Solution.tla
```

The translated `Solution.tla` SHA-256 is
`e469aa5dfeb5f47ba97741629d65ec77ef0e5f58f3b27bc520e21d1d08c7ed01`.

## Reproduction commands

```sh
.venv/bin/tlabench lint-contract tasks/private/recoverable-atomic-commit
.venv/bin/tlabench validate-task --private \
  tasks/private/recoverable-atomic-commit
.venv/bin/tlabench audit-evaluator-api \
  tasks/private/recoverable-atomic-commit
.venv/bin/tlabench audit-traces \
  tasks/private/recoverable-atomic-commit \
  examples/submissions/recoverable-atomic-commit/oracle \
  --jar tools/tla2tools.jar --jobs 1 \
  --output curation/mutants/recoverable-atomic-commit/trace-audit-refreeze.json
.venv/bin/tlabench score \
  tasks/private/recoverable-atomic-commit \
  examples/submissions/recoverable-atomic-commit/oracle \
  --jar tools/tla2tools.jar --workers 1
.venv/bin/tlabench score \
  tasks/private/recoverable-atomic-commit \
  examples/submissions/recoverable-atomic-commit/pluscal \
  --jar tools/tla2tools.jar --workers 1
```

Docker scores use image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with `--docker --workers 1`.

## Remaining review boundary

Independent source/model review, adjudicator signoff, blind reconstruction,
lexical leakage review, and a fresh frontier-agent calibration remain open.
