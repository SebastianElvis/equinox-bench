# azure-engine-reclamation-recovery bounded semantic promotion

Generated from frozen probe `registry/declared-surface-gold-probe-smallest10-v5.json` at SHA-256
`fa77413e977bd74b24b06c514ee0abda97039c3a015945f47223b6a187991e0a`.

## Evidence

- Probe version: `declared-surface-smallest10-v5`
- Classification: `pass`
- Oracle module: `EngineReclamation`
- Source SHA-256: `55c847ae88b1f317b4a9f0de52c6c510367a62d3370a9bb41e21f5ad00e855c4`
- Config SHA-256: `57fc0d7226457d930b4799fa9e763998f1a5d7731bc08f1a3deca4d32dbd7976`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 68978 | 11425 | 14 | 1.045409750999994 |
| `candidate_behavior_in_oracle` | 68978 | 11425 | 14 | 1.006077875999992 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
