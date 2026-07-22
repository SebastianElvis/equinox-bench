# two-phase-commit-protocol bounded semantic promotion

Generated from frozen probe `registry/declared-surface-configured-spec-second5-v1.json` at SHA-256
`51d2b36e807931f326564f011a880709d0c1a19825c91e744562c8b1691467d2`.

## Evidence

- Probe version: `declared-surface-configured-spec-second5-v1`
- Classification: `pass`
- Oracle module: `TwoPhase`
- Source SHA-256: `e6e72ed0097cca55e80b97af33c3bc54792a504bcbdf639d6d9c666f49c17817`
- Config SHA-256: `6f443b596657a26c817ee130a89c0ba84aa1cd06a60d07db449d06382de4fd87`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 1434 | 288 | 11 | 0.6636908749999293 |
| `candidate_behavior_in_oracle` | 1434 | 288 | 11 | 0.6484344170000895 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
