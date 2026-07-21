# resource-allocator-refinement bounded semantic promotion

Generated from frozen probe `registry/declared-surface-alias-small3-v1.json` at SHA-256
`0c7d907c11362d7d03debd05affb59754b9a89188fbdf0fdd5d885a36ebc84e6`.

## Evidence

- Probe version: `declared-surface-alias-small3-v1`
- Classification: `pass`
- Oracle module: `AllocatorRefinement`
- Source SHA-256: `7c3900880a1a6235440d37818e43e9a2d818af4645b2bca1964a144adc95fb74`
- Config SHA-256: `685ae012385ee06d906b81eb716b0342de9a985c610edef48ee3e4cba487242f`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 7544 | 1690 | 7 | 0.7895375840000725 |
| `candidate_behavior_in_oracle` | 7544 | 1690 | 7 | 0.8055306260000634 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
