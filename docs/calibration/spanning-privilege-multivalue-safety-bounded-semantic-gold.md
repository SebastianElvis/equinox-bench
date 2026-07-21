# spanning-privilege-multivalue-safety bounded semantic promotion

Generated from frozen probe `registry/declared-surface-spire-two-v5.json` at SHA-256
`24914c7195d89a252028290f41d654f44b3fedeef0adc4faceff040fb4655195`.

## Evidence

- Probe version: `spire-two-config-binding-v5`
- Classification: `pass`
- Oracle module: `SPSafe`
- Source SHA-256: `06d526d9cc6c98d57342fa62c2bc2603da46d4979e9fdd6be3fee4d853000941`
- Config SHA-256: `b3a7d3592d86dec6fd6bf973cb86d87305db893d3a2debb0aac335cb3b4de2cf`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 36342 | 8488 | 19 | 2.501551917000029 |
| `candidate_behavior_in_oracle` | 36342 | 8488 | 19 | 2.7333836680001014 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
