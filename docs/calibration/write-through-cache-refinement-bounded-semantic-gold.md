# write-through-cache-refinement bounded semantic promotion

Generated from frozen probe `registry/declared-surface-write-through-cache-exact-config-v1.json` at SHA-256
`276b712f3264701639413d82629a3889e00c5eb227f29611cdb694f177a59b50`.

## Evidence

- Probe version: `write-through-cache-exact-config-v1`
- Classification: `pass`
- Oracle module: `MCWriteThroughCache`
- Source SHA-256: `e17b34c769b096b638fa472198b9e52490145dd02ef3eff66b8fa00b0c734019`
- Config SHA-256: `70e81dc54d02f8c23b64858f1cf943a0834d1eeaef3e170622b4c460d0c13ffd`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 33366 | 5196 | 18 | 2.030122125000048 |
| `candidate_behavior_in_oracle` | 33366 | 5196 | 18 | 1.9622177510000256 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
