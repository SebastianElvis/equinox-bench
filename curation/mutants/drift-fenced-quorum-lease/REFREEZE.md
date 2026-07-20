# Drift-fenced quorum lease refreeze

## Frozen package

- Final task digest:
  `sha256:058ca6be0d70c8336ae463015c08d59897e1e0c2b3ec2b31afb7d9d4a540bda0`.
- The direct reference submission digest is
  `sha256:fb29692d5803f9b5251419a0a1ceb55f39e6b1b1d52902377e442ce1310d940e`.
- The genuine PlusCal submission digest is
  `sha256:a5c0626adc872632561c2d33629d330a58f0228a101cc27651d78c316e520bf3`.
- The corpus contains 20 positive and 20 negative machine-audited traces,
  12 retained and machine-killed mutants, and four explicit fairness/lasso
  cases. The evaluator additionally runs eight liveness checks.

## Semantic repair

The earlier liveness formula used an existentially selected ready quorum.
That property is false under per-action weak fairness: crashes can alternate
between two servers so that some quorum is always ready while no particular
server grant remains continuously enabled. The frozen contract now quantifies
over every fixed quorum. A client that continuously retains the same ready
quorum must activate; rotating availability discharges each fixed-quorum
premise. The prompt, oracle, hidden check, fact sheet, and all mutants use this
same interpretation.

## Direct and PlusCal parity

The PlusCal model uses one-label tagged processes for every required
parameterized action. Translation therefore introduces no program-counter
variable or intermediate projected states. Apart from the additional
translator package-build diagnostic, direct TLA+ and translated PlusCal have
identical check verdicts, exit codes, generated-state counts, and
distinct-state counts.

Both modes pass all ten mandatory gates locally and in the pinned evaluator
image
`tla-agent-bench@sha256:7333fbce28926b4835304cffeaf0ad1dbe4fbba01cb7419acbae876d398f8f69`.
Each complete score executes 14,869,960 generated states and 2,166,529
distinct states across its diagnostics. The three exhaustive execution
configurations are:

| Configuration | Generated | Distinct |
|---|---:|---:|
| small | 157,468 | 21,412 |
| medium | 6,140,068 | 891,055 |
| edge | 183,631 | 29,730 |

Evidence files:

- `direct-local-score-refreeze.json`
- `pluscal-local-score-refreeze.json`
- `direct-docker-score-refreeze.json`
- `pluscal-docker-score-refreeze.json`
- `trace-audit-refreeze.json`
- `results-refreeze/*.json`
- `audit.json`

## Isolated property controls

The direct reference source was temporarily changed for each control and then
restored byte-for-byte to the canonical oracle.

- `Safety == FALSE` fails only the safety gate:
  `safety-false-score-refreeze.json`.
- `Liveness == FALSE` fails only the liveness gate:
  `liveness-false-score-refreeze.json`.

The restored direct package, translated PlusCal package, private task, contract
lint, and evaluator API audit all validate.
