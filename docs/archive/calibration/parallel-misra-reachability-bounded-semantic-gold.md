# parallel-misra-reachability bounded semantic promotion

Generated from frozen probe `registry/declared-surface-sany-export-next8-binding-retry-v2.json` at SHA-256
`b8232491e67f8c1140d9c8bed1d95f1f3dadcee6b2b6754a1840c133094160c2`.

## Evidence

- Probe version: `declared-surface-sany-export-next8-binding-retry-v2`
- Classification: `pass`
- Oracle module: `APParReach`
- Source SHA-256: `332a28d6cce37977f41f0738da3037683a45b33225f364f4575c9354730c0caa`
- Config SHA-256: `f90ea4628f6abef0821b2d064cf4c2115c706483114c6bd0b7b10004525ced62`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 6868 | 2094 | 24 | 0.7016237919999639 |
| `candidate_behavior_in_oracle` | 6868 | 2094 | 24 | 0.7159572919999846 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
