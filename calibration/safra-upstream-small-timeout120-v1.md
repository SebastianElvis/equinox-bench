# Safra exact upstream-small 120-second retry

The SANY-clean 60-second report was frozen before this one permitted retry at
the maximum audited 120-second per-direction limit. Inputs remain the exact
upstream `EWD998Small.cfg` (`N = 3`), immutable `EWD998.tla` transition root,
and recovered pinned CommunityModules closure.

Both directions still time out. At the last progress reports:

| Direction | Generated | Distinct | Queue | Depth |
|---|---:|---:|---:|---:|
| Oracle behavior in candidate | 28,484,226 | 4,790,670 | 1,783,300 | 14 |
| Candidate behavior in oracle | 28,023,819 | 4,717,226 | 1,756,870 | 14 |

The frozen report is
`registry/declared-surface-upstream-small-safra-timeout120-v1.json`, SHA-256
`a78cf85dbd98b4a91348676bd884dbe0e6cf932425dfb7c75bf553c285939179`.
The growing queues show that the exact finite scope is too large for this
bounded-equivalence gate. The result is diagnostic only: no semantic verdict
and no promoted contract.

## Source

- [Pinned protocol root](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/EWD998.tla)
- [Pinned smaller configuration](https://github.com/tlaplus/Examples/blob/47b0e2cc0268836b89f5ce451f38e5df5f1cf773/specifications/ewd998/EWD998Small.cfg)
