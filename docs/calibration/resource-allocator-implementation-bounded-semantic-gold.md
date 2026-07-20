# resource-allocator-implementation bounded semantic promotion

Generated from frozen probe `registry/declared-surface-gold-probe-smallest10-v2.json` at SHA-256
`c45d586820d3017fd5b7c8b9936894ad2a2c1d7915f49d500a22de33dcea1965`.

## Evidence

- Probe version: `declared-surface-smallest10-v2`
- Classification: `pass`
- Oracle module: `AllocatorImplementation`
- Source SHA-256: `209c8953785972a12c699370fc39085ad732ec534bd7ed5b573a48a6ea3ba72e`
- Config SHA-256: `89187ace6f8b6f743fc8bd0cdf0a7efbfdabbd992ce989f037e22b4edcc08b70`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 82115 | 17701 | 16 | 1.5927968339999552 |
| `candidate_behavior_in_oracle` | 82115 | 17701 | 16 | 1.556536250000022 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
