# CCF single-node semantic binding

## Positive semantic surface

The binding uses the unchanged upstream `MCSingleNode.cfg` configuration at
CCF commit `ded6766afb0dbe0604f70a1e67c5ac29a158a162`. Its SHA-256 is
`8c697f2544cdd017d20b4d41b602b73ba9041a2e279af898344ceec08787a4ab`.

The oracle is the pinned `MCSingleNode` module. The observable state is the
complete upstream state tuple `<<history, ledgerBranches>>`. The initial-state
operator is inherited `Init`. The next-state operator is
`MCNextSingleNodeAction`. The finite constants in `semantic-small.cfg` are an
exact extraction from `MCSingleNode.cfg`; no scope was changed or invented.

The identity candidate changes only the outer module header from
`MCSingleNode` to `Solution`. This reversible change produced candidate
SHA-256 `55ba64c2838ccaf787386982da265a9036ab33fd7f3de9b45f4327c02a0be545`.
TLC Tools 1.7.4 passed the complete finite comparison in both directions:

| Direction | Generated states | Distinct states | Depth | TLC time |
|---|---:|---:|---:|---:|
| Oracle behavior in candidate | 152,006 | 63,449 | 15 | 2.37 s |
| Candidate behavior in oracle | 152,006 | 63,449 | 15 | 2.26 s |

The run used the network-disabled `tla-agent-bench:semantic-current` image,
eight workers, 16 GB of memory, and a 60-second limit per direction. The
diagnostic report is stored as `exact-source-identity.json` and was generated as
`ccf-single-node-exact-positive-v1` on 2026-07-22. The frozen report has
SHA-256 `99e8f2a41b4539e5871fb783e0412d3e81128a7a6e1af5270d86ee1a0b3feafb`.
This is bounded identity evidence, not an official model score and not a
proof of unbounded equivalence.

## Expected negative control

`MCSingleNodeCommitReachability.cfg` is not the semantic scope. It is the
unchanged upstream reachability check for `SomeCommittedTxDebugInv`. TLC finds
the intended counterexample after 41 generated and 34 distinct states at
depth 7. The configuration SHA-256 is
`ced02585339159b09bb94f44863641e5b81116b01071e74986705a754f8c041a`.
This expected witness shows that a committed-status event is reachable. It
must not make the positive semantic binding fail.

Sources:

- [MCSingleNode.tla](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNode.tla)
- [MCSingleNode.cfg](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNode.cfg)
- [MCSingleNodeCommitReachability.cfg](https://github.com/microsoft/CCF/blob/ded6766afb0dbe0604f70a1e67c5ac29a158a162/tla/consistency/MCSingleNodeCommitReachability.cfg)
