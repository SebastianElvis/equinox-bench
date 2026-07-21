# nbacg-failure-sensitive-atomic-commit bounded semantic promotion

Generated from frozen probe `registry/declared-surface-replacements-first3-v1.json` at SHA-256
`1360c5539bdd01ad13ff25232b65449e129d1822ec3992bb93968600c5f40463`.

## Evidence

- Probe version: `declared-surface-replacements-first3-v1`
- Classification: `pass`
- Oracle module: `nbacg_guer01`
- Source SHA-256: `01beedb7aa321e51e626d11fd71298113c56995173569a9814be599f5943703d`
- Config SHA-256: `b1199492ce23f3cbbd4d06d3df6461c52df20de86808a4335747867c8968d717`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 184460 | 24922 | 16 | 1.311811624999999 |
| `candidate_behavior_in_oracle` | 184460 | 24922 | 16 | 1.2209892090000007 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
