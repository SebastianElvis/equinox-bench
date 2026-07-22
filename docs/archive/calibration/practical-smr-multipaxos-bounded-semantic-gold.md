# practical-smr-multipaxos bounded semantic promotion

Generated from frozen probe `registry/declared-surface-upstream-small-multipaxos-timeout120-v1.json` at SHA-256
`a5af62d17babaa1e856a738bec6be28b43f532dd11eed74822d6adc6a4a091a3`.

## Evidence

- Probe version: `upstream-exact-smaller-config-timeout120-v1`
- Classification: `pass`
- Oracle module: `MultiPaxos_MC`
- Source SHA-256: `de29fa4029bb0f678ce5b325faa273397a18b91f867d72cf20f3b6dd9925beee`
- Config SHA-256: `0cc59be82d3e1e06f850ca272582b6982a06f75fe6f8d14ad36d1c207d50e24b`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 6478046 | 2062561 | 28 | 95.81661566800005 |
| `candidate_behavior_in_oracle` | 6478046 | 2062561 | 28 | 96.39297771099996 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
