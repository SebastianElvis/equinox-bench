# mongodb-range-deletion-secondary-safety bounded semantic promotion

Generated from frozen probe `registry/declared-surface-mongodb-range-exact-config-v1.json` at SHA-256
`98415e8c8857d699615c159218f1c158c15d62fee8934022c8166c744b095024`.

## Evidence

- Probe version: `mongodb-range-exact-config-v1`
- Classification: `pass`
- Oracle module: `MCRangeDeletionsSecondaryNodes`
- Source SHA-256: `9a7aab6ab61a4d2ed334e962c40799dbaa016386ec1915935f95fe9fc63e88f4`
- Config SHA-256: `dc6effb651894d4c6dd126ec88bacea9955df3e4a031a57bbd37b0b07dc8b08c`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 111 | 39 | 8 | 0.6908076250000001 |
| `candidate_behavior_in_oracle` | 111 | 39 | 8 | 0.6350785000000001 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
