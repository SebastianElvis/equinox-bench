# dining-philosophers bounded semantic promotion

Generated from frozen probe `registry/declared-surface-gold-probe-smallest10-v2.json` at SHA-256
`c45d586820d3017fd5b7c8b9936894ad2a2c1d7915f49d500a22de33dcea1965`.

## Evidence

- Probe version: `declared-surface-smallest10-v2`
- Classification: `pass`
- Oracle module: `DiningPhilosophers`
- Source SHA-256: `2290c338922895e78990171ce5a5bfe80c9470bd5c9bb1ff8f58ed1563f6d4ff`
- Config SHA-256: `9a96d81b6117e554a654f0eec209f9e768527bd2b2693350ae38d8140b73a8d5`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 403 | 67 | 29 | 0.6549937510000063 |
| `candidate_behavior_in_oracle` | 403 | 67 | 29 | 0.6590877920000366 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
