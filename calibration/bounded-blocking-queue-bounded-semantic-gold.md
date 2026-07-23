# bounded-blocking-queue bounded semantic promotion

Generated from frozen probe `registry/declared-surface-gold-probe-smallest10-v2.json` at SHA-256
`c45d586820d3017fd5b7c8b9936894ad2a2c1d7915f49d500a22de33dcea1965`.

## Evidence

- Probe version: `declared-surface-smallest10-v2`
- Classification: `pass`
- Oracle module: `BlockingQueue`
- Source SHA-256: `f69a5717596f1989cd5a5b933005f3ea6cccadada4e45438a8cf4500ee68935a`
- Config SHA-256: `970d9c419d17c7752613c151556da4eb410d980af2446b9fda5f5437e7aefa04`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 13913 | 1600 | 16 | 0.7459898749999638 |
| `candidate_behavior_in_oracle` | 13913 | 1600 | 16 | 0.7535611670000435 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
