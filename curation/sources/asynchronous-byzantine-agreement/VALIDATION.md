# Validation record

## Frozen package

- Task ID: `asynchronous-byzantine-agreement`
- Task digest:
  `sha256:8b6695b03bbd016613d571f64d878de90240ed67f6c1fe1174a07b2933113aee`
- Evaluator image:
  `tla-agent-bench@sha256:e1085480517b37f2d2234795588c2dd288d298f9ea73ec2e5c68085cabc9c462`
- Sandbox: Docker with network disabled by the evaluator
- TLA+ Tools: repository-pinned `tools/tla2tools.jar`

Both the direct TLA+ oracle and the genuine PlusCal submission passed all ten
mandatory gates in the pinned Docker evaluator. The result artifacts are:

- `oracle-score-docker.json`, SHA-256
  `8c6bd6328a417e74b18fd706521286e8b4dcf6c98cd0c7c464c2f0d7b75c63d4`
- `pluscal-score-docker.json`, SHA-256
  `b0b9b117ecdc15ba695dc4a1c2a0f275337de67a648d28646acfa3b873fc49e4`

## Evidence

- Exact projected traces: 22 positive and 21 negative; all 43 machine
  validated.
- Trace audit: `trace-audit.json`, SHA-256
  `888a50ffb8eff2c4c0b92ee49ed4b57afdd30fe68613975da5083304e1cb83fb`
- Retained mutants: 14; every mutant failed at least one authoritative gate.
- Mutant kill rate: 100%.
- Mutant audit: `mutant-audit.json`, SHA-256
  `f5c75f0952f23b4f0dbbd60f16bf8cd9c829ecfc03f126bbceb7e61a5d916f4e`
- Fairness/lasso cases: 7, including candidate/required/full fairness,
  unfair, missing ECHO or READY delivery, and missing-decision variants.
- Evaluator API audit: valid across 21 configurations.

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
