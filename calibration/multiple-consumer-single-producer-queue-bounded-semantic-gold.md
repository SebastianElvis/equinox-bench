# multiple-consumer-single-producer-queue bounded semantic promotion

Generated from frozen probe `registry/declared-surface-configured-spec-third4-v1.json` at SHA-256
`57d76d4acf0ca0250e7df9c1226a379c4e81a854ffdda1668554ffd15d6bc81c`.

## Evidence

- Probe version: `declared-surface-configured-spec-third4-v1`
- Classification: `pass`
- Oracle module: `MCSPQueue`
- Source SHA-256: `206f90b385ef65296d4b6515752cc4ef8e3d589f68c3a5734f92586db00e56f8`
- Config SHA-256: `0147c7ada64b2f78bf88208391b055de1371948cc4e1b9d20bb971f55213dd31`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 394311 | 78347 | 49 | 3.4103056270000707 |
| `candidate_behavior_in_oracle` | 394311 | 78347 | 49 | 3.4590683770002215 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
