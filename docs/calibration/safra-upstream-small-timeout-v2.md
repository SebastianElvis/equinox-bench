# Safra exact upstream-small probe v2

After recovering the pinned CommunityModules dependency closure, the exact
upstream `EWD998Small.cfg` reaches SANY and TLC in both refinement directions.
The configuration reduces only `N` from 4 to 3 and retains the same immutable
`EWD998.tla` root and `Spec` entrypoint.

Both directions compute 192 initial states and time out at the fixed 60-second
limit. The last retained progress snapshots are:

| Direction | Generated | Distinct | Queue |
|---|---:|---:|---:|
| Oracle behavior in candidate | 1,321,051 | 279,039 | 137,891 |
| Candidate behavior in oracle | 1,324,201 | 279,757 | 138,277 |

The frozen report is
`registry/declared-surface-upstream-small-safra-v2.json`, SHA-256
`ee1f0c8cf4d6b3caf7d6b6ed86a22468b794406c3e42a48a586e8edc8485ebac`.
This establishes executable state-space cost only. A timeout proves neither
semantic equivalence nor inequivalence, so no contract is promoted.

## Source

- [Pinned protocol root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/EWD998.tla)
- [Pinned smaller configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/EWD998Small.cfg)
