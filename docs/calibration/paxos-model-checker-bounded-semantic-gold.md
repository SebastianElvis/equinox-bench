# paxos-model-checker bounded semantic promotion

Generated from frozen probe `registry/declared-surface-paxos-exported-constant-retry-v1.json` at SHA-256
`e88bbe05670d27e3a0116bf8a7689e723bf315de830e1ee4249596f21b7dcf10`.

## Evidence

- Probe version: `declared-surface-paxos-exported-constant-retry-v1`
- Classification: `pass`
- Oracle module: `MCPaxos`
- Source SHA-256: `4bfd984ceba025ea50abeda3a54ea74acb7dbba3380c44afba87a9130cade3ee`
- Config SHA-256: `a6ffd0be786ea1110c0454bb1c79ffd72425882b81b59a406ee510ec6f29d7d0`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 107 | 25 | 9 | 0.729942666999932 |
| `candidate_behavior_in_oracle` | 107 | 25 | 9 | 0.7552075000000968 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
