# Incarnation-fenced termination refreeze

## Result

The exact prompt-version 1.0 contract is machine-audited at normalized task
digest
`sha256:6ff33fb0ebe725b043b5a8246096d86daed214285cb7ee9886d7157baa3bec72`.
The direct TLA+ oracle and genuinely translated PlusCal implementation each
pass all ten mandatory gates locally and in the pinned networkless evaluator.
All four scores report 70,419 aggregate distinct TLC states.

The direct submission digest is
`sha256:b550493cdf2c374ae95ff240b6e2094697e8e34201e8e4bc6b9d506bfc4944e8`;
the translated PlusCal submission digest is
`sha256:3c38904ff4b8734714ebb4f028ada94c809bde9849d7f2f39bd987b2af36fa0f`.

## Contract repair

The three public configurations and the direct oracle configuration previously
used plural `INVARIANTS TypeOK Safety`. The evaluator's candidate-property
isolation rewrites singular invariant declarations, so the plural form could
couple `Safety` to otherwise independent stages. The refreeze uses two singular
`INVARIANT` declarations. All evidence below was collected after that repair.

## Evidence

- Contract lint: two type aliases and eleven observable variables, zero issues.
- Private task validation: pass.
- Evaluator API isolation: 21 generated configurations, pass.
- Direct trace audit: 20 positive and 20 negative witnesses, 40/40 validated.
- PlusCal trace audit: the same 40/40 witnesses with identical per-witness
  state and result digests.
- Mutant audit: 12/12 retained mutants killed at the common
  pre-normalization evaluated digest
  `sha256:55812e1c04cb28a60a6c0de95f4a208be96088c035762f6f91a3dcaf0ef3f58d`.
- Fairness/liveness: fair delivery, completion, retry, recovery,
  reconciliation, and declaration succeed; unfair stuttering and the omitted
  acknowledgement, declaration, or reconciliation variants produce their
  designated temporal counterexamples.
- Candidate-property isolation: `Safety == FALSE` fails only `safety`;
  `Liveness == FALSE` fails only `liveness`.

Canonical artifacts:

- `trace-audit-direct-final.json`
- `trace-audit-pluscal-final.json`
- `audit-refreeze.json`
- `results-refreeze/`
- `direct-local-score-final.json`
- `direct-docker-score-final.json`
- `pluscal-local-score-final.json`
- `pluscal-docker-score-final.json`
- `property-safety-false.json`
- `property-liveness-false.json`

The older `audit.json` is historical evidence for the pre-repair contract.

## Genuine PlusCal construction

The PlusCal source assigns a process family to each observable transition. One
loop label is one protocol action, so translation introduces no intermediate
projected state. Tuple process identifiers carry the complete public
parameters; transparent wrappers expose the required heterogeneous signatures.
Weak fairness is generated for work and acknowledgement delivery, completion,
retry, recovery, reconciliation, and declaration. Sending and bounded crashing
remain unfair, matching the direct specification.

The source was translated by PlusCal 1.11 inside the pinned image:

```sh
docker run --rm --network none --read-only \
  --tmpfs /tmp:rw,nosuid,nodev,size=64m --user 10001:10001 \
  -v "$PWD:/work:rw" \
  -w /work/examples/submissions/incarnation-fenced-termination/pluscal \
  --entrypoint java \
  tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69 \
  -cp /opt/tla/tla2tools.jar pcal.trans -nocfg Solution.tla
```

The translated `Solution.tla` SHA-256 is
`ce7384fd2056b1db2ca05f4dae0cb501408b241909a5e248bac0690c609190c5`.
`examples/submissions/incarnation-fenced-termination/pluscal/SEMANTIC-MAPPING.json`
records every action and fairness correspondence.

## Reproduction commands

```sh
uv run tlabench lint-contract \
  tasks/private/incarnation-fenced-termination
uv run tlabench validate-task \
  tasks/private/incarnation-fenced-termination --private
uv run tlabench audit-evaluator-api \
  tasks/private/incarnation-fenced-termination
uv run tlabench audit-traces \
  tasks/private/incarnation-fenced-termination \
  examples/submissions/incarnation-fenced-termination/oracle \
  --jar tools/tla2tools.jar --jobs 1 \
  --output curation/mutants/incarnation-fenced-termination/trace-audit-direct-final.json
uv run tlabench score \
  tasks/private/incarnation-fenced-termination \
  examples/submissions/incarnation-fenced-termination/oracle \
  --jar tools/tla2tools.jar --workers 1
uv run tlabench score \
  tasks/private/incarnation-fenced-termination \
  examples/submissions/incarnation-fenced-termination/pluscal \
  --jar tools/tla2tools.jar --workers 1
```

Docker scores use image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`
with `--docker --workers 1`.

## Remaining review boundary

Independent source/model review, adjudicator signoff, blind reconstruction,
lexical leakage review, and a fresh frontier-agent calibration remain open.
