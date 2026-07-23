# lamport-bakery-model-checker bounded semantic promotion

Generated from frozen probe `registry/declared-surface-sany-export-binding-retry-v2.json` at SHA-256
`3654e7cd03a3a160279dc92e5237bdf5c7db83228ffcf5712c9b14c820295df9`.

## Evidence

- Probe version: `declared-surface-sany-export-binding-retry-v2`
- Classification: `pass`
- Oracle module: `MCBakery`
- Source SHA-256: `e30e4fc5558357406b890b3249eda6ec0ec7d5e191b1469adc3774990c1fbe25`
- Config SHA-256: `27204f5e0a0a6dc62748f1148d7aa65ed0a8d7e1cb0bf9daf59beee57246c8f5`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 12962 | 2303 | 39 | 0.8530588329999773 |
| `candidate_behavior_in_oracle` | 12962 | 2303 | 39 | 0.8159872509999957 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
