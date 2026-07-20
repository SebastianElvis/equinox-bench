# kame-orphan-chain-adoption bounded semantic promotion

Generated from frozen probe `registry/declared-surface-gold-probe-smallest10-v4.json` at SHA-256
`c4378bce6fdbb36ce1b4930fb0696187e88444d729f1a54cda0f4ff6a7676a1f`.

## Evidence

- Probe version: `declared-surface-smallest10-v4`
- Classification: `pass`
- Oracle module: `OrphanChain_adopt`
- Source SHA-256: `0692d0d45db76b347e7a601a87aa900c4e1438f244e557b216a2a9b6ed2ef6fa`
- Config SHA-256: `029ae7316295a2b885c40bbae138d417a6780610cb36518c0f1a19a1b2437245`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 8357 | 1715 | 20 | 0.786425874999992 |
| `candidate_behavior_in_oracle` | 8357 | 1715 | 20 | 0.8110202510000022 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
