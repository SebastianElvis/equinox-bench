# poison-pill-blocking-queue bounded semantic promotion

Generated from frozen probe `registry/declared-surface-configured-spec-first10-v1.json` at SHA-256
`2b9f1ed4874820093e28bb99c9dadd01c52e589edbd8960c2e5b86bf438af2bf`.

## Evidence

- Probe version: `declared-surface-configured-spec-first10-v1`
- Classification: `pass`
- Oracle module: `BlockingQueuePoisonPill`
- Source SHA-256: `4bb60a1dd82683329cb79ad5eec634c542c7959dc93e9632d8fe8b2e5d80c219`
- Config SHA-256: `28343800e7b15c4adceb38b36381f5cfaf4b994f875fe87fab87f9406b71dbd5`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 5005559 | 977598 | 15 | 12.39548125600004 |
| `candidate_behavior_in_oracle` | 5005559 | 977598 | 15 | 12.393646047000061 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
