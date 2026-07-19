# Validation record

## Frozen package

- Task ID: `asynchronous-byzantine-agreement`
- Task digest:
  `sha256:a5769cd2f625d23c91c2cce4ae9bee98af80e075e5bf9a6c01fb3a2444c245c8`
- Evaluator: local network-independent evaluator
- TLA+ Tools: repository-pinned `tools/tla2tools.jar`

Both the direct TLA+ oracle and the genuine PlusCal submission passed all ten
mandatory gates at the exact final digest. The result artifacts are:

- `oracle-score-final.json`, SHA-256
  `49368dfdee0cc03b6e27d659d6b8cb57661524b8618c14856f989f66b3fb65b8`
- `pluscal-score-final.json`, SHA-256
  `511dac7edc2d8ac1e04b795b38d833ba75461d2db29e36e8d8db44c320db2925`

The diagnostic counterfactuals are independently effective:

- `safety-false-score-final.json` fails only the safety gate, SHA-256
  `16293be6bdcb4099ac759afb850afc9ede69a85b7452ba54894c0a9262dab2bf`;
- `liveness-false-score-final.json` fails only the liveness gate, SHA-256
  `6f202787c5348b250e39f9472c0e7bf65737d67b2a0a2a929fca94842c3c81b6`.

Older Docker result files in this directory attest an earlier pre-contract
digest and are retained only as historical evidence; they are not presented
as verification of the final digest.

## Evidence

- Exact projected traces: 22 positive and 21 negative; all 43 machine
  validated.
- Trace audit: `trace-audit-contract.json`, SHA-256
  `888a50ffb8eff2c4c0b92ee49ed4b57afdd30fe68613975da5083304e1cb83fb`
- Retained mutants: 14; every mutant failed at least one authoritative gate.
- Mutant kill rate: 100%.
- Mutant audit: `mutant-audit.json`, SHA-256
  `6a2018c401c3127f806837c3f10284237fe61ec12c2628d35f246e37947e8696`
- Fairness/lasso cases: 7, including candidate/required/full fairness,
  unfair, missing ECHO or READY delivery, and missing-decision variants.
- Evaluator API audit: valid across 22 configurations.

## Exhaustive scope timings

On the local eight-worker audit:

- small, four nodes with one Byzantine fault and a correct transmitter:
  11,076 distinct states;
- medium, four nodes with one Byzantine fault and a faulty transmitter:
  74,173 distinct states;
- edge, one correct node and no faults: 7 distinct states in under one second.

The four-node safety scopes deliberately bound total receipt events so they
exhaust well below the two-minute acceptance limit while reaching every
action and a threshold-backed decision. Deterministic four-node temporal
scenarios exercise both a correct transmitter causing all three correct
recipients to decide and a faulty transmitter causing a first decision to
relay to all correct recipients. A participant permutation preserves the
correct-transmitter verdict.

## Source ambiguity retained for reviewers

The official artifact's name suggests general asynchronous Byzantine
agreement, but its state represents only one candidate value. This task
therefore does not claim to evaluate cross-value agreement, quorum
intersection, or randomized binary consensus. Its deterministic per-instance
weak fairness is a benchmark-strengthened progress contract, not the paper's
probabilistic scheduler assumption or the artifact's aggregate fairness. The
prompt, fact sheet, and hidden properties consistently state the narrower
single-candidate Bracha–Toueg Byzantine broadcast projection.
