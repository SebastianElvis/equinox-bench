# Validation record

## Frozen package

- Task ID: `asynchronous-byzantine-agreement`
- Task digest:
  `sha256:3aa47574013cc2ae976f0a9d30f40ca20bf7a378f85369356da249486f3acc00`
- Evaluator image:
  `tla-agent-bench@sha256:e1085480517b37f2d2234795588c2dd288d298f9ea73ec2e5c68085cabc9c462`
- Sandbox: Docker with network disabled by the evaluator
- TLA+ Tools: repository-pinned `tools/tla2tools.jar`

Both the direct TLA+ oracle and the genuine PlusCal submission passed all ten
mandatory gates in the pinned Docker evaluator. The result artifacts are:

- `oracle-score-docker.json`, SHA-256
  `66941066421f09a0b6c9da7a994e64e90de7137ed301eea5cf6405422342ea06`
- `pluscal-score-docker.json`, SHA-256
  `3d372426af19e903cbe9aea8374eea7260deff69c1bfc18bb8d311b398b5da6d`

## Evidence

- Exact projected traces: 21 positive and 21 negative; all 42 machine
  validated.
- Trace audit: `trace-audit.json`, SHA-256
  `a92300c778d38babaa05e96974343f5f25ad8740d344e0f0b25b0d2900788bbc`
- Retained mutants: 14; every mutant failed at least one authoritative gate.
- Mutant kill rate: 100%.
- Mutant audit: `mutant-audit.json`, SHA-256
  `45ea4f5e762f41b1319fe3d49eaf1c39266f1fce7546a6870e706ab434a519af`
- Fairness/lasso cases: 6, including candidate/required/full fairness and
  unfair, missing READY-delivery, and missing-decision variants.
- Evaluator API audit: valid across 18 configurations.

## Exhaustive scope timings

On the local eight-worker audit:

- small, four nodes with one Byzantine fault and a correct transmitter:
  11,076 distinct states in about 2.2 seconds;
- medium, four nodes with one Byzantine fault and a faulty transmitter:
  28,225 distinct states in about 2.6 seconds;
- edge, one correct node and no faults: 7 distinct states in under one second.

The four-node safety scopes deliberately bound total receipt events so they
exhaust well below the two-minute acceptance limit while reaching every
action and a threshold-backed decision. Source-faithful liveness and
per-action fairness are checked in the unconstrained singleton temporal
scope; exact medium traces separately exercise faulty-transmitter selection,
READY amplification, and relay to a second decision.

## Source ambiguity retained for reviewers

The official artifact's name suggests general asynchronous Byzantine
agreement, but its state represents only one candidate value. This task
therefore does not claim to evaluate cross-value agreement or randomized
binary consensus. The prompt, fact sheet, and hidden properties consistently
state the narrower one-value broadcast projection.
