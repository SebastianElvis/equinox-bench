# peterson-lock-refinement bounded semantic promotion

Generated from frozen probe `registry/declared-surface-gold-probe-smallest10-v2.json` at SHA-256
`c45d586820d3017fd5b7c8b9936894ad2a2c1d7915f49d500a22de33dcea1965`.

## Evidence

- Probe version: `declared-surface-smallest10-v2`
- Classification: `pass`
- Oracle module: `Peterson`
- Source SHA-256: `0cad3a0a34bdf495606aa0b3a27d58d2a6568b4d1a4fe4bdc4b45d723a90cba7`
- Config SHA-256: `59b3e1aee1c1bb778175d5a3dbe968934228c58e9b757f2ee29d142cad63c055`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 119 | 42 | 11 | 0.6936953750000612 |
| `candidate_behavior_in_oracle` | 119 | 42 | 11 | 0.6727717920000487 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
