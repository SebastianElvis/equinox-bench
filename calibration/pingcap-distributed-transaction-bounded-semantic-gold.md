# pingcap-distributed-transaction bounded semantic promotion

Generated from frozen probe `registry/declared-surface-upstream-small-pingcap-transaction-v2.json` at SHA-256
`67187618d312c4525063ec67127f7cb4a9ec79b5e27c3b76d8c4ece79a796a9e`.

## Evidence

- Probe version: `upstream-exact-smaller-config-v2`
- Classification: `pass`
- Oracle module: `DistributedTransaction`
- Source SHA-256: `19ce09ec5c10fff030ebdfa92bc9b049a86dc02aceddcbbf345640124a32c9ba`
- Config SHA-256: `b79d5fd2fa3455f851ddca5597499fe524c0389b833ad6471cf2a8ebcdcc45f6`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 17691 | 1722 | 22 | 1.2011039999999866 |
| `candidate_behavior_in_oracle` | 17691 | 1722 | 22 | 1.0616025009999248 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
