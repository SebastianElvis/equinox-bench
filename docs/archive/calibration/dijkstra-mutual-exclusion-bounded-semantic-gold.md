# dijkstra-mutual-exclusion bounded semantic promotion

Generated from frozen probe `registry/declared-surface-broad-empty-constant2-retry-v2.json` at SHA-256
`02f3166e76f864be1d3ba66b53dfd1e1d56d3c2c2d691790bd291743c3043f86`.

## Evidence

- Probe version: `declared-surface-broad-empty-constant2-retry-v2`
- Classification: `pass`
- Oracle module: `MC`
- Source SHA-256: `592100b6baef4ec24cca79c97bdb5c7b83e7f7b7f2174b7a12a3591c69a6786c`
- Config SHA-256: `63ab878b931a5e20e455805d08ea5e0e8acf54429041a6b3667713fba71237c4`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 373692 | 90882 | 54 | 2.3987647090000337 |
| `candidate_behavior_in_oracle` | 373692 | 90882 | 54 | 2.2099362930000552 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
