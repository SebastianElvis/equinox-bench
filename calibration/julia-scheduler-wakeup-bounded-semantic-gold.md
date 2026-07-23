# julia-scheduler-wakeup bounded semantic promotion

Generated from frozen probe `registry/declared-surface-replacements-first3-v1.json` at SHA-256
`1360c5539bdd01ad13ff25232b65449e129d1822ec3992bb93968600c5f40463`.

## Evidence

- Probe version: `declared-surface-replacements-first3-v1`
- Classification: `pass`
- Oracle module: `MCFixed`
- Source SHA-256: `2fbc197b19ed43df87e61eea91738273c52f05b3f62d14adb680c8f654b50648`
- Config SHA-256: `1b3022471187ad0ff07c2c7e9b6d6ba39b9c0e86f6f80821fca87b9037de30c4`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 5494 | 1248 | 18 | 1.518840751 |
| `candidate_behavior_in_oracle` | 5494 | 1248 | 18 | 1.108703126 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
