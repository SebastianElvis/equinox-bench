# byzantine-paxos-consensus bounded semantic promotion

Generated from frozen probe `registry/declared-surface-gold-probe-smallest10-v3.json` at SHA-256
`0ba30c70ec739ccd01764c5c78fcf5041608f2107a252e08c6eeeff84c58a942`.

## Evidence

- Probe version: `declared-surface-smallest10-v3`
- Classification: `pass`
- Oracle module: `Consensus`
- Source SHA-256: `5b877e93b31c982e80b1443127bc2c50c090d7f8d729d468f3b42849315205bf`
- Config SHA-256: `b565780a83d15ee93ae45529170484cefe56d948318b25389c68b5442fd0a34c`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 8 | 4 | 2 | 0.6983334999999897 |
| `candidate_behavior_in_oracle` | 8 | 4 | 2 | 0.6668736669998907 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
