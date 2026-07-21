# tcp-connection-establishment bounded semantic promotion

Generated from frozen probe `registry/declared-surface-tcp-replacement-v5.json` at SHA-256
`7323627195d735c36abc9900688df6722f4677bcd80669af6bae2911b25ef0ec`.

## Evidence

- Probe version: `declared-surface-tcp-replacement-v5`
- Classification: `pass`
- Oracle module: `MCtcp`
- Source SHA-256: `7b8b8167e2bd0ab8991168afd4a1c057906939ffb6166cd93ea283fe002c606e`
- Config SHA-256: `bcff6863df5e5bb08459ce22596c03ab988dd28fea3cfd5b0be2266ea0ca6876`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`
- Effective upstream initialization: `Init <- MCInit`
- Upstream state constraint: `NoRetransmission`
- Upstream action constraint: `SingleActiveOpen`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 4388 | 1182 | 14 | 0.838140208 |
| `candidate_behavior_in_oracle` | 4388 | 1182 | 14 | 0.786914501 |

## Limitations

- This is a finite, header-only identity control.
- It validates bounded safety behavior, including the configured state and
  action constraints. It does not validate the upstream fairness or temporal
  property as a candidate liveness obligation.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
