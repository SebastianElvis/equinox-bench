# mpmc-condition-variable-queue bounded semantic promotion

Generated from frozen probe `registry/declared-surface-direct-small3-v1.json` at SHA-256
`5a4ba87c0562450a56c9d01571cb158dae40ae9927f3c89c4af0a0abe3c99b7d`.

## Evidence

- Probe version: `direct-small3-v1`
- Classification: `pass`
- Oracle module: `queue`
- Source SHA-256: `d71debcba2ad4557e154b5d7b9fa5a364cec6506a944b70b2e17564278eec334`
- Config SHA-256: `753138839788ba02a824e199189b20269bc57c507946fe392e88d61d52f67d06`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 41 | 10 | 6 | 0.8268486670000357 |
| `candidate_behavior_in_oracle` | 41 | 10 | 6 | 0.8751819589999741 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
