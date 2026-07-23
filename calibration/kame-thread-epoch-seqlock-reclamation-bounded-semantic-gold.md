# kame-thread-epoch-seqlock-reclamation bounded semantic promotion

Generated from frozen probe `registry/declared-surface-gold-probe-smallest10-v5.json` at SHA-256
`fa77413e977bd74b24b06c514ee0abda97039c3a015945f47223b6a187991e0a`.

## Evidence

- Probe version: `declared-surface-smallest10-v5`
- Classification: `pass`
- Oracle module: `ChunkRecycle_threadepoch`
- Source SHA-256: `17ac12408d2058ae80353b1776aa8b96857fabec15184483fddf851cb9a04ca6`
- Config SHA-256: `ba1fbca14504c410aa8a4ccb6dee7ceeb129ce1d0d437ce46169377c885924c7`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 5138891 | 1445052 | 61 | 33.571120222999994 |
| `candidate_behavior_in_oracle` | 5138891 | 1445052 | 61 | 32.963331141 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
