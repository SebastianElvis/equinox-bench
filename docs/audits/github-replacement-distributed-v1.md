# GitHub distributed replacement audit v1

## Result

This search found one usable repository family: Spire. It provides two clean
unchanged finite TLC surfaces, one for single-value Spire safety and one for
multi-value Spanning Privilege safety. They are related, so they should count
as one lineage family even if both become tasks.

LogPaxos also passes unchanged, but it duplicates the benchmark's existing
Paxos and Multi-Paxos family. It is a reserve, not a preferred replacement.
The other repositories fail a hard gate.

| Repository | License | Best exact surface | Unchanged TLC | Decision |
|---|---|---|---|---|
| [ailidani/paxi](https://github.com/ailidani/paxi/tree/6823d0b0fb1690a906391bcd5b4e0b01486ea2bd) | MIT | `wpaxos.tla` + `wpaxos.cfg`, `Inv = TypeOK /\ Safety` | Parsed and explored 190,854 distinct states, then reported deadlock | Reject: non-clean run and high Paxos duplication |
| [nano-o/SCP-TLA](https://github.com/nano-o/SCP-TLA/tree/db7774849a24cf08f93634776c27704d42f62d82) | No repository license | Balloting refinement, balloting liveness, and nomination pairs | Not run | Reject: redistribution rights are unclear |
| [obsidiandynamics/spire-tla](https://github.com/obsidiandynamics/spire-tla/tree/bd241558169cb70f95bb97aed620c9160b932733) | BSD-3-Clause | `SpireSafe` and `SPSafe` | Both pass: 62 seconds and 1 second | Recommend two surfaces as one lineage family |
| [google/bgpr](https://github.com/google/bgpr/tree/8815406169260567b3a39d526651e2fdaf31d273) | Apache-2.0 | BGP graceful-restart routing and restart pairs | Not run | Blocked: required `Option.tla` is downloaded by a script, and provenance is unresolved |
| [Cjen1/consensus-tlaplus](https://github.com/Cjen1/consensus-tlaplus/tree/48d85802c39cb46c92d033d093d4095ea746fdd9) | MIT | LogPaxos, U2PC, PNoC | LogPaxos passes in 118 seconds; U2PC exceeds the small budget; PNoC deadlocks | Keep LogPaxos only as a duplicate reserve |
| [Shadylukin/Neumann](https://github.com/Shadylukin/Neumann/tree/2a6cb7d0ed1bbd92cce5a5239d073f25e866cee0) | Apache-2.0 OR MIT | Raft, fault-aware 2PC, membership | Not run | Reject: TLA+ introduction explicitly credits Claude Opus 4.6 and lineages duplicate the slate |

No source, constant, configuration, or protocol transition was changed. The
runtime checks used the exact upstream configurations and a read-only checkout.
Deadlock was kept as an error when the upstream config did not disable it.

## Recommended sources

### Spire single-value safety

- Root: [`SpireSafe.tla`](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SpireSafe.tla)
- Protocol dependency: [`Spire.tla`](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/Spire.tla)
- Config: [`SpireSafe.cfg`](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SpireSafe.cfg)
- Checks: `Inv`, `SingularPrimedPerRound`,
  `ChosenRequiresEarlierUnprimedOffers`, and `Consistency`.
- Exact run: 697,505 generated states, 116,708 distinct states, depth 24,
  no error, 62 seconds with 8 CPUs and 16 GB.

The [repository README](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/README.md)
maps the modules to the algorithm, gives run commands, and links the
[Spire paper](https://www.techrxiv.org/articles/preprint/Spire_A_Cooperative_Phase-Symmetric_Solution_to_Distributed_Consensus/13531136).
The repository history is from 2020-2021, with no AI attribution.

### Spanning Privilege multi-value safety

- Root: [`SPSafe.tla`](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SPSafe.tla)
- Protocol dependency: [`SP.tla`](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SP.tla)
- Config: [`SPSafe.cfg`](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SPSafe.cfg)
- Checks: `PrivilegedProposerSeparation`,
  `SingularityOfExercisedPrivilege`, `LastChosenOffsetSeparation`, and
  `WidestGapInLog`.
- Exact run: 13,932 generated states, 4,246 distinct states, depth 19,
  no error, 1 second with 4 CPUs and 8 GB.

This model is fast and has several meaningful invariants beyond type safety.
It is a strong source-ready replacement. It is related to Spire, so using both
does not create two independent lineages.

The upstream liveness pair
[`SpireLive.tla`](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SpireLive.tla)
and
[`SpireLive.cfg`](https://github.com/obsidiandynamics/spire-tla/blob/bd241558169cb70f95bb97aed620c9160b932733/SpireLive.cfg)
is meaningful, but it did not finish within the two-minute small-run check. At
the diagnostic stop it had 593,304 distinct states and 222,682 queued states.
Keep it as a possible medium configuration, not a source-ready small task.

## Clean duplicate reserve

The pinned
[`LogPaxos/MC.tla`](https://github.com/Cjen1/consensus-tlaplus/blob/48d85802c39cb46c92d033d093d4095ea746fdd9/LogPaxos/MC.tla),
[`LogPaxos.tla`](https://github.com/Cjen1/consensus-tlaplus/blob/48d85802c39cb46c92d033d093d4095ea746fdd9/LogPaxos/LogPaxos.tla),
and
[`MC.cfg`](https://github.com/Cjen1/consensus-tlaplus/blob/48d85802c39cb46c92d033d093d4095ea746fdd9/LogPaxos/MC.cfg)
pair passes unchanged. TLC generated 22,387,980 states, found 1,595,531
distinct states, reached depth 33, and finished in 118 seconds with no error.
The config checks `Consistency` and one temporal property.

The source is licensed under MIT and has incremental 2021-2024 history with no
AI attribution. Its own
[`README`](https://github.com/Cjen1/consensus-tlaplus/blob/48d85802c39cb46c92d033d093d4095ea746fdd9/LogPaxos/README.md)
says it is adapted from the repository's Paxos model. Because the scored slate
already contains Paxos and practical Multi-Paxos, this is not a new lineage.

## Rejected or blocked sources

### Paxi WPaxos

The [MIT-licensed repository](https://github.com/ailidani/paxi/tree/6823d0b0fb1690a906391bcd5b4e0b01486ea2bd)
has good protocol documentation and old, low-contamination-risk history. Its
[`wpaxos.tla`](https://github.com/ailidani/paxi/blob/6823d0b0fb1690a906391bcd5b4e0b01486ea2bd/tla/wpaxos.tla)
and
[`wpaxos.cfg`](https://github.com/ailidani/paxi/blob/6823d0b0fb1690a906391bcd5b4e0b01486ea2bd/tla/wpaxos.cfg)
pair checks committed-value agreement. However, the exact run reports a
deadlock after 190,854 distinct states. The config does not disable deadlock
checking. We must not repair it. WPaxos also has high lineage overlap with the
many Paxos tasks already in the slate.

### Stellar SCP

[`nano-o/SCP-TLA`](https://github.com/nano-o/SCP-TLA/tree/db7774849a24cf08f93634776c27704d42f62d82)
is technically attractive. Its
[`README`](https://github.com/nano-o/SCP-TLA/blob/db7774849a24cf08f93634776c27704d42f62d82/README.md)
documents balloting refinement, safety, liveness, and nomination. Exact pairs
include
[`TLCBalloting.tla`](https://github.com/nano-o/SCP-TLA/blob/db7774849a24cf08f93634776c27704d42f62d82/TLCBalloting.tla)
with
[`TLCBalloting.cfg`](https://github.com/nano-o/SCP-TLA/blob/db7774849a24cf08f93634776c27704d42f62d82/TLCBalloting.cfg),
and
[`Nomination.tla`](https://github.com/nano-o/SCP-TLA/blob/db7774849a24cf08f93634776c27704d42f62d82/Nomination.tla)
with
[`Nomination.cfg`](https://github.com/nano-o/SCP-TLA/blob/db7774849a24cf08f93634776c27704d42f62d82/Nomination.cfg).

The pinned repository has no LICENSE or COPYING file. This blocks
redistribution and runtime admission regardless of technical quality.

### Google BGPR

[`google/bgpr`](https://github.com/google/bgpr/tree/8815406169260567b3a39d526651e2fdaf31d273)
is Apache-2.0 and models a useful new BGP graceful-restart lineage. Its
[`README`](https://github.com/google/bgpr/blob/8815406169260567b3a39d526651e2fdaf31d273/README.md)
gives TLC and Apalache commands. The documented TLC roots import `Option.tla`,
but that module is absent from the checkout. The README requires
[`apalache-files.sh`](https://github.com/google/bgpr/blob/8815406169260567b3a39d526651e2fdaf31d273/apalache-files.sh)
to download it. Therefore the pinned source is not an unchanged,
self-contained root/config package.

Provenance is also unresolved. The entire repository appears in one initial
commit dated 2026-06-19. There is no explicit AI attribution, but the squashed
post-frontier history cannot support a clean contamination decision.

### Other consensus-tlaplus surfaces

The U2PC pair is meaningful and well commented, but the exact run did not
finish in the two-minute small budget. At the last progress line it had
294,013 distinct states and 162,346 states queued. It may be usable as a medium
task after a longer unchanged run, but it is not source-ready for the small
gate.

The
[`PNoC.tla`](https://github.com/Cjen1/consensus-tlaplus/blob/48d85802c39cb46c92d033d093d4095ea746fdd9/conspire/PNoC.tla)
and
[`PNoC.cfg`](https://github.com/Cjen1/consensus-tlaplus/blob/48d85802c39cb46c92d033d093d4095ea746fdd9/conspire/PNoC.cfg)
pair resolves from the repository root but reports a deadlock after 20
distinct states. The config does not disable deadlock checking.

The abstract Conspire model configs are stored below `conspire/models`, while
their imported protocol modules are in the parent directory. TLC cannot load
the unchanged layout. Fixing it would require a copy, path adapter, or wrapper,
which is outside this audit.

### Neumann

Neumann has excellent-looking
[`TLA+ documentation`](https://github.com/Shadylukin/Neumann/blob/2a6cb7d0ed1bbd92cce5a5239d073f25e866cee0/specs/tla/README.md),
dual Apache/MIT licensing, exact configs, and many meaningful properties.
However, the
[`TLA+ introduction commit`](https://github.com/Shadylukin/Neumann/commit/3da27fa368baace7e37a5b5a6bec8188d58d97fd)
explicitly credits Claude Opus 4.6 as co-author. The later
[`formal-verification documentation commit`](https://github.com/Shadylukin/Neumann/commit/d5dfc64b12addca701a690ab81379ed3a1066018)
does too. This is direct benchmark contamination, so no runtime was performed.
Its Raft, 2PC, and membership lineages also overlap the current slate.

## Reproducibility

Runtime checks used TLC 2.19 from `tools/tla2tools.jar`, SHA-256
`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`,
inside the pinned `eclipse-temurin:21-jre` image with no network. Checkouts were
mounted read-only. The full commit pins, file hashes, properties, runtime
counts, and direct links are in
[`registry/github-audit-replacement-distributed-v1.yaml`](../../registry/github-audit-replacement-distributed-v1.yaml).
