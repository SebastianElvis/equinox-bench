# Early Fable 5 diagnostic: three incomplete tasks at 500k

Date: 2026-07-22

This is a construction diagnostic, not a benchmark score. Claude Code with
Claude Fable 5 ran seed 1 on three exact-bound tasks under the former
60-minute, 500,000-token, 200-tool-call profile. The repository was hidden and
the local TLA+ tools were available.

| Task | Duration | Tokens | Tool calls | Result |
|---|---:|---:|---:|---|
| Client-centric two-phase locking | 750.515 s | 545,870 | 5 | Token limit; no `Solution.tla` |
| MVCC transaction termination | 834.170 s | 519,397 | 5 | Token limit; no `Solution.tla` |
| TCP connection establishment | 649.177 s | 541,064 | 5 | Token limit; no `Solution.tla` |

All three semantic sidecars stopped before comparison because no candidate
module existed. Therefore semantic equivalence was not assessed, and every
official score field remains null. These outcomes show that 500,000 tokens can
be an artificial generation bottleneck; they do not show that the tasks are
semantically hard.

The next diagnostic uses the current 90-minute, 2,000,000-token, 300-tool-call
profile. Only semantically calibrated tasks may later enter the official
three-seed result.

The compact evidence is stored in the matching
`registry/frontier-raw-*-claude-seed1-v2.json` and
`registry/frontier-diagnostic-*-claude-seed1-v2.json` records. Trajectories and
temporary workspaces remain excluded; their hashes are recorded in the compact
records.
