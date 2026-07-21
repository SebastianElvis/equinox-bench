# readers-writers-lock bounded semantic promotion

Generated from frozen probe `registry/declared-surface-readers-exported-constant-retry-v1.json` at SHA-256
`a95b3b0315cf6aeb7ea02a23cf3d87b349803d6a19a2772870d34430cf079612`.

## Evidence

- Probe version: `declared-surface-readers-exported-constant-retry-v1`
- Classification: `pass`
- Oracle module: `MC`
- Source SHA-256: `ebaa5772aab4758cfc62d249dcae493c60008ced982f428764212feb14a33366`
- Config SHA-256: `71c402125bae63c3ac0cf685d990282ab50f8b360f1cfdc8749ad9c1a33f636f`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 81201 | 21527 | 13 | 1.3591728339999918 |
| `candidate_behavior_in_oracle` | 81201 | 21527 | 13 | 1.190952875999983 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
