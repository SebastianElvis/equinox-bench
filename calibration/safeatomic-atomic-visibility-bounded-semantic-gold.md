# safeatomic-atomic-visibility bounded semantic promotion

Generated from frozen probe `registry/declared-surface-direct-small3-v1.json` at SHA-256
`5a4ba87c0562450a56c9d01571cb158dae40ae9927f3c89c4af0a0abe3c99b7d`.

## Evidence

- Probe version: `direct-small3-v1`
- Classification: `pass`
- Oracle module: `SafeAtomicSmoke`
- Source SHA-256: `f094889f3acb76d5e5793d6b3c426de569fbf5eb703a95170bfb4ab9746b3170`
- Config SHA-256: `01c69bb5d525af23b0435a23a00591edf9cdd99aee9e3bc267094581b94405e5`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 66 | 15 | 5 | 0.8945107509999843 |
| `candidate_behavior_in_oracle` | 66 | 15 | 5 | 0.8909126250000554 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
