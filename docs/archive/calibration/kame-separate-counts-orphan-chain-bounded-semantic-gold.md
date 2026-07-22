# kame-separate-counts-orphan-chain bounded semantic promotion

Generated from frozen probe `registry/declared-surface-gold-probe-smallest10-v3.json` at SHA-256
`0ba30c70ec739ccd01764c5c78fcf5041608f2107a252e08c6eeeff84c58a942`.

## Evidence

- Probe version: `declared-surface-smallest10-v3`
- Classification: `pass`
- Oracle module: `OrphanChain_pathB`
- Source SHA-256: `767fa5d246c4eed2839acd9db0dc01942fa28d908a78ae5f0eef454a63f1594b`
- Config SHA-256: `8654fac2bec74624b8dcf6988cf3b1e5837ba918c168580cf4964c185127f234`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 9244 | 1944 | 14 | 0.8126880000002075 |
| `candidate_behavior_in_oracle` | 9244 | 1944 | 14 | 0.7903060419998837 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
