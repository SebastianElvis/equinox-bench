# ewd840-ring-termination bounded semantic promotion

Generated from frozen probe `registry/declared-surface-gold-probe-smallest10-v3.json` at SHA-256
`0ba30c70ec739ccd01764c5c78fcf5041608f2107a252e08c6eeeff84c58a942`.

## Evidence

- Probe version: `declared-surface-smallest10-v3`
- Classification: `pass`
- Oracle module: `EWD840`
- Source SHA-256: `4a42e8a67c7ecb8425c6e370a5d3b180ad697751128d7b331e778afbcd29b747`
- Config SHA-256: `9a217ccbacc3209c0b132606eef01ccd62c5fc2889cc2ce32c06b478bb9f0e89`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 2303 | 302 | 9 | 0.683024875000001 |
| `candidate_behavior_in_oracle` | 2303 | 302 | 9 | 0.6745762919999834 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
