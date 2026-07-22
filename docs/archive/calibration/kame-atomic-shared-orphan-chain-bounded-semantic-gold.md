# kame-atomic-shared-orphan-chain bounded semantic promotion

Generated from frozen probe `registry/declared-surface-gold-probe-smallest10-v4.json` at SHA-256
`c4378bce6fdbb36ce1b4930fb0696187e88444d729f1a54cda0f4ff6a7676a1f`.

## Evidence

- Probe version: `declared-surface-smallest10-v4`
- Classification: `pass`
- Oracle module: `OrphanChain_atomicshared`
- Source SHA-256: `5089dc0a67a22813f034e561c3b7750b5c8c0c812d011e45a9fe523c1e6d973d`
- Config SHA-256: `30218ebfe94333ee0b9c1791543134914e9dfeb875bc29fc142d88c4c9ddea62`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 1235 | 269 | 10 | 0.6890089590000059 |
| `candidate_behavior_in_oracle` | 1235 | 269 | 10 | 0.7002187080000084 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
