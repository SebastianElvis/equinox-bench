# GitHub replacement audit: Byzantine and coordination tasks

## Result

This search found five sources that passed the original file and runtime
checks. A later contamination check excluded four of them. The official result
is now:

- 1 admitted clock task.
- 0 admitted Byzantine tasks.
- 4 open slots: 3 Byzantine and 1 election, membership, clock, snapshot, or
  termination task.

All five runtime-verified sources use exact upstream TLA+ files and configs. We
did not add or repair protocol transitions, invariants, constants, or bounds.
Runtime success is not enough: source authorship must also be independent from
the model families evaluated by the benchmark. The full machine-readable
evidence is in
[`registry/github-replacement-audit-byzantine-election-v1.yaml`](../registry/github-replacement-audit-byzantine-election-v1.yaml).

The checks follow [`SOURCE-ADMISSION.md`](SOURCE-ADMISSION.md). In short, a
source must be legal to redistribute, understandable from prose, pinned to one
commit, runnable as published, bounded by its authors, and checked against a
real safety or liveness property. These rules stop us from silently creating a
new protocol while importing an incomplete artifact.

## Admitted sources

| Task | What it models | Why it was chosen | Upstream evidence | TLC result |
|---|---|---|---|---:|
| Alexander dual writes with vector clocks | Two clients update a database and cache through FIFO queues while vector clocks track causality. | It is a clock and storage-consistency task with a documented race. The published temporal property has an expected counterexample, which is useful for testing whether an agent preserves a known bug. | [source](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/dual-writes/vector_clock/dual_writes_vector_clock.tla), [config](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/dual-writes/vector_clock/dual_writes_vector_clock.cfg), [description](https://github.com/Alexander-N/tla-specs/blob/e17070a97205ced3b306bfb80268517781578b7c/dual-writes/README.md), MIT | Expected counterexample after 17 transitions |

## Runtime-verified but excluded after contamination check

The following sources remain useful search evidence, but they must not appear
in the official benchmark evaluated with Claude or Codex-family agents.

| Source | Runtime evidence | Contamination evidence | Decision |
|---|---:|---|---|
| Gemot chained HotStuff | 7,227 distinct states in 3 s | The exact TLA+ path [commit](https://github.com/justinstimatze/gemot/commit/17b77784c02e46ba47fbd5ff46ca81427ad839ab) names Claude Opus 4.7 as co-author. | `ai_authorship_risk` |
| Navio weighted checkpoint accountability | 34,040 distinct states in 4 s | The initial exact TLA+ artifact [commit](https://github.com/nav-io/navio-bridge-protocol/commit/1505a6c5fe635641a2a63efece6c31d16b8eaa08) names Claude Fable 5 as co-author. | `ai_authorship_risk` |
| Elara Byzantine seal liveness | 96 distinct states in 1 s | The initial release [commit](https://github.com/navigatorbuilds/elara-mesh/commit/7058ed7607f7b648fce33e3de502d8134661aabc) says this is a curated fresh-history mirror and internal history is omitted. | `unauditable_authorship_history` |
| Melissi neighbourhood supply | 13 distinct states in less than 1 s | The exact TLA+ path [commit](https://github.com/misaakidis/melissi/commit/7948427d756b8b2ddd878bb2e7e9b81470012ba6) names Claude Opus 4.8 as co-author. | `ai_authorship_risk` |

This does not claim that these models are wrong. It means they cannot provide
an independent test of the same model families that helped create them.

## Reserves

Two sources run, but do not count as independent admissions:

- [Polikow Bully election](https://github.com/polikow/bully_election/tree/84a9ff5da170ca4966fc0e0e3fa1a02098e55e44)
  uses `RandomSubset` to choose failed peers. Repeated TLC runs can explore
  different initial states, so official scoring would not be deterministic.
- [Viri HotStuff-2](https://github.com/RockyOmvi/Viri/tree/b270c7b57aa3cf7a316a6ac1d11ba82e79c53fb8)
  runs quickly, but duplicates the HotStuff lineage and uses BUSL-1.1.

## Main rejections

Fourteen rejection records are in the registry. The most useful lessons are:

| Reason | Examples |
|---|---|
| No clear redistribution license | AdaptiveBFT Supplement, Solidus HotStuff-2, three vector-clock repositories |
| No finite config or meaningful configured property | Filecoin Gossip-PBFT, Isaac DeFrain ABA, Tier4 leader election |
| Exact upstream files do not parse or load | Bloomberg BlazingMQ election, brrq rotation, RZ HotStuff Alpha, edgedlt HotStuff-2 configs |
| Exact finite run exceeds 120 seconds | Heidi Howard PBFT, Antfly snapshot transfer |
| Wrong scope or duplicate lineage | PCTA scalar aggregation and several HotStuff encodings |
| Restrictive source license | UltraDAG consensus uses BUSL-1.1 until 2030 |

We must not fix these files inside the benchmark. If an upstream project later
publishes a working config or a clear license, we can audit a new pinned commit.

## Recommended next action

Use only the Alexander vector-clock source as a replacement input. Continue the
search for three Byzantine sources and one coordination source with auditable,
human-independent history. Run the authorship check before spending time on a
full TLC audit. Keep file hashes, source commits, and path-history evidence in
every task record.
