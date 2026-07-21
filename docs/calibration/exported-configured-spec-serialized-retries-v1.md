# Exported configured-specification serialized retries

Two exported configured-specification tasks were retried one at a time with no
overlapping semantic-probe container. Both used exact transitive `Spec`,
`Init`, `Next`, and observable-state resolution plus audited source
configuration binding.

| Task | Candidate in oracle | Oracle in candidate | Verdict |
|---|---:|---:|---|
| `snapshot-isolation-key-value-store` | 60-second timeout | 60-second timeout | authoritative runtime timeout |
| `lamport-fast-mutual-exclusion` | 60-second timeout | 60-second timeout | authoritative runtime timeout |

All four directions passed SANY, started TLC, and explored reachable states.
Neither run produced a semantic counterexample, and neither exhausted its
bounded comparison. They therefore remain runtime-limited diagnostics and are
not eligible for semantic-contract promotion.

The reports pin the exact dedicated-audit SHA-256 used at execution. After the
runs, the generic runner acquired host-wide semantic-sidecar locking; this
changed the runner's whole-file hash but not exported-specification resolution
or the selected task evidence. The canonical dedicated audit was regenerated
for that lock-only revision. Companion attestations preserve the executed
input hash and report hashes without rewriting runtime evidence.

`phantom-read-copy-update-memory-safety` was not retried: exact transitive state
resolution rejects its duplicate exported `Sections` declaration, so no
source-grounded observable vector can be selected automatically.

No task was promoted by this retry milestone.
