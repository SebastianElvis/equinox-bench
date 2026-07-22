# cf1s-one-step-crash-consensus bounded semantic promotion

Generated from frozen probe `registry/declared-surface-cf1s-timeout120-v1.json` at SHA-256
`62c0bdb445603ef46d1288805ff55e82053156918dd690b25ac9a253ad0f9ffc`.

## Evidence

- Probe version: `declared-surface-cf1s-timeout120-v1`
- Classification: `pass`
- Oracle module: `cf1s_folklore`
- Source SHA-256: `50dec6842e4af32c020bf0d72dd2c7b11cc89b574218aa206c23c04ad3d1e7e2`
- Config SHA-256: `7d0a10cbdee6feff4759fdbfd28f08ff3aefae05d665a03177486d787bcf8af8`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 24495606 | 2057174 | 25 | 101.66140463000005 |
| `candidate_behavior_in_oracle` | 24495606 | 2057174 | 25 | 79.93292411999994 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
