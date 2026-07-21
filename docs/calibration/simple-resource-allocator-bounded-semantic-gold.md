# simple-resource-allocator bounded semantic promotion

Generated from frozen probe `registry/declared-surface-direct-next3-exact-config-v1.json` at SHA-256
`ebda040410da0fd073e47dee036b8ec8c0d9447cade65ef47970ce0571288624`.

## Evidence

- Probe version: `declared-surface-direct-next3-exact-config-v1`
- Classification: `pass`
- Oracle module: `SimpleAllocator`
- Source SHA-256: `39180889fb44ea7cbba47e97c2fa727a54c43f8f7ff983caf61d67eb0a2db0e3`
- Config SHA-256: `584308b2df46126ebb5423d58186ec149ae5048c348b6cb48f052fb3ec5305ca`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 2033 | 400 | 6 | 0.6767793749997963 |
| `candidate_behavior_in_oracle` | 2033 | 400 | 6 | 0.7129897080001228 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
