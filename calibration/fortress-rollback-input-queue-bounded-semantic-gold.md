# fortress-rollback-input-queue bounded semantic promotion

Generated from frozen probe `registry/declared-surface-replacements-next5-v1.json` at SHA-256
`df31162b41a51427abfc2f91747c1f6ee7e0d177328f9d2b814cc6207965c9aa`.

## Evidence

- Probe version: `declared-surface-replacements-next5-v1`
- Classification: `pass`
- Oracle module: `InputQueue`
- Source SHA-256: `c31cd28c08707e2d657361baa48ee6163d8ec9fcb66ec21a4ee4600cc6485507`
- Config SHA-256: `dc5e74b521ad02ca2b7680922d07cb12f54ea82d7eb9c73248b4a6f6c3a8cd79`
- Semantic equivalence assessed: `true`
- Semantic pass: `true`
- Official pass: `null`

| Direction | Generated | Distinct | Depth | TLC seconds |
|---|---:|---:|---:|---:|
| `oracle_behavior_in_candidate` | 1124482 | 56540 | 11 | 11.414940505000004 |
| `candidate_behavior_in_oracle` | 1124482 | 56540 | 11 | 11.412047881000007 |

## Limitations

- This is a finite, header-only identity control.
- It does not establish unbounded equivalence or agent performance.
- It does not create an official benchmark verdict.
