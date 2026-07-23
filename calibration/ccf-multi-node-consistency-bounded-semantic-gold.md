# ccf-multi-node-consistency bounded semantic promotion

Generated from frozen probe `registry/declared-surface-configured-spec-first10-v1.json` at SHA-256
`2b9f1ed4874820093e28bb99c9dadd01c52e589edbd8960c2e5b86bf438af2bf`.

## Evidence

- Probe version: `declared-surface-configured-spec-first10-v1`
- Classification: `pass`
- Oracle module: `MCMultiNode`
- Source SHA-256: `f1cdaab64e7283f907c01e566e76ebb724116f1e9361a1a827b2bbf9cf4d5f80`
- Config SHA-256: `9b18a94a8647d8bd2353ae20c92796279435df6f82dc3ad0b0e774b95617e2c0`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 5442490 | 1546226 | 15 | 54.84807140000004 |
| `candidate_behavior_in_oracle` | 5442490 | 1546226 | 15 | 55.145842525000035 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
