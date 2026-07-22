# Contract-mapped prompt semantic-sufficiency audit

## Scope and result

This audit covers the 29 tasks in scored-slate order that, at commit
`bfb94d9f09fb95066fa72b7733a0ee3951f2a271`, have committed
`semantic-contract.yaml` and `semantic-small.cfg` sidecars. The companion
[machine-readable report](contract-prompt-semantic-sufficiency.yaml) is
authoritative for per-criterion verdicts, full evidence lists, and proposed
clarifications.

| Verdict | Tasks |
|---|---:|
| Pass | 9 |
| Needs source-grounded prompt clarification | 20 |
| Total | 29 |

A pass means the structured NL is sufficient for the narrow interface used by
complete-state bounded bidirectional comparison:

1. every reachable string/model-value atom inside contracted state is stated
   exactly;
2. required source actions have exact names, arities, and parameter order;
3. constant and derived-identifier types needed to instantiate arbitrary
   finite configurations are stated without revealing hidden cardinalities.

This is deliberately stricter than asking whether a knowledgeable human could
infer a plausible model. If two reasonable encodings use different process
indices or control atoms, identity comparison reports a semantic mismatch even
when their protocol-level behavior is isomorphic. Such a result is a prompt
defect, not task difficulty.

## Per-task findings

Evidence references below point to committed local copies of pinned upstream
sources. “Clarify” means adding facts already explicit in those sources; it
does not authorize writing or repairing protocol transitions.

| Task | Verdict | Exact evidence | Finding and source-grounded clarification |
|---|---|---|---|
| `abstract-thread-barrier` | Needs fix | Prompt `breadth-tasks/abstract-thread-barrier/prompt.md:5-12,40-52`; oracle `breadth-tasks/abstract-thread-barrier/upstream/specifications/barriers/Barrier.tla:11-20`; config `semantic-small.cfg:1` | `"b0"`/`"b1"` and `b0(self)`/`b1` are now exact, but process IDs remain ambiguous. State that `N` is positive and `ProcSet` is exactly `1..N`. |
| `asyncio-lock-cancel-holder-bug` | Needs fix | Prompt `breadth-tasks/asyncio-lock-cancel-holder-bug/prompt.md:5-15,29-35,57-64`; oracle `breadth-tasks/asyncio-lock-cancel-holder-bug/upstream/asyncio-lock/step1.tla:21-87`; config `semantic-small.cfg:1-13` | State atoms and task domain are adequate. Add exact actions `Acquire(task)`, `Release(task)`, `WakeUp(task)`, `Cancel(task)`, and nullary `Finished`. |
| `auxiliary-variable-lock` | Pass | Prompt `breadth-tasks/auxiliary-variable-lock/prompt.md:5-11,18-24,41-48`; oracle `breadth-tasks/auxiliary-variable-lock/upstream/specifications/locks_auxiliary_vars/Lock.tla:38-78` | Processes 1/2, all pc literals, state, and action/operator signatures are exact. |
| `azure-bufferpool-wake-before-release-wedge` | Needs fix | Prompt `breadth-tasks/azure-bufferpool-wake-before-release-wedge/prompt.md:5-24,96-110`; oracle `breadth-tasks/azure-bufferpool-wake-before-release-wedge/upstream/cmd/unbounded-storage/models/bufferpool-singleflight/BufferpoolSingleflight.tla:100-156`; config `semantic-small.cfg:1-9` | Bind prose stages to exact `st` atoms `"init"`, `"want"`, `"lead"`, `"needpg"`, `"io"`, `"park"`, `"read"`, `"done"` and `ss` atoms `"Idle"`, `"Loading"`, `"Ready"`, `"Error"`. |
| `azure-cow-btree-crash-consistency` | Needs fix | Prompt `breadth-tasks/azure-cow-btree-crash-consistency/prompt.md:5-22,30-49,67-75`; oracle `breadth-tasks/azure-cow-btree-crash-consistency/upstream/cmd/unbounded-storage/models/copy-on-write/CowBtreeCrash.tla:25-57,98-115`; config `semantic-small.cfg:1-7` | Declare exact page-kind, crash-outcome, and read-result atoms: `"meta"`/`"leaf"`, `"clean"`/`"torn"`/`"drop"`, and `"hit"`/`"miss"`. |
| `bounded-blocking-queue` | Needs fix | Prompt `breadth-tasks/bounded-blocking-queue/prompt.md:5-13,21-27,49-57`; oracle `breadth-tasks/bounded-blocking-queue/upstream/BlockingQueue.tla:19-55,72-93`; config `semantic-small.cfg:1-4` | Add `NotifyOther(Others)`, `Wait(t)`, `Put(t,d)`, and `Get(t)`; state that `d` is the acting producer identity in `Next`. |
| `btree-key-value-store-core` | Needs fix | Prompt `breadth-tasks/btree-key-value-store-core/PROMPT.md:5-15,22-32,48-57`; oracle `breadth-tasks/btree-key-value-store-core/upstream/specifications/btree/kvstore.tla:29-47,54-126`; config `semantic-small.cfg:1-12` | Declare `Ops` as the exact strings `"get"`, `"insert"`, `"delete"`, `"update"` and `op` as `Ops ∪ {NIL}`. |
| `byzantine-paxos-consensus` | Pass | Prompt `breadth-tasks/byzantine-paxos-consensus/prompt.md:5-12,18-22,39-45`; oracle `breadth-tasks/byzantine-paxos-consensus/upstream/specifications/byzpaxos/Consensus.tla:83-108`; config `semantic-small.cfg:1` | The single finite value-set constant, complete chosen state, and nullary transition API are sufficient. |
| `ccf-raft-model-checking` | Needs fix | Prompt `breadth-tasks/ccf-raft-model-checking/prompt.md:5-18,63-74`; wrapper `breadth-tasks/ccf-raft-model-checking/upstream/tla/consensus/MCccfraft.tla:4-39,47-115`; oracle `breadth-tasks/ccf-raft-model-checking/upstream/tla/consensus/ccfraft.tla:47-183,629-1377`; config `semantic-small.cfg:1-51` | “Source constants”, `Handle*`, and `Rcv*` are not exact declarations. Generate a source-derived appendix enumerating all contracted model-value families, finite wrapper domains/aliases, and every required action signature. |
| `chameneos-concurrency-game` | Needs fix | Prompt `breadth-tasks/chameneos-concurrency-game/prompt.md:5-18,27-38,57-66`; oracle `breadth-tasks/chameneos-concurrency-game/upstream/specifications/Chameneos/Chameneos.tla:9-47`; config `semantic-small.cfg:1-5` | Quote exact Color atoms `"blue"`, `"red"`, `"yellow"`; retain `Faded` and `MeetingPlaceEmpty` as distinct nullary model-value operators. |
| `dining-philosophers` | Pass | Prompt `breadth-tasks/dining-philosophers/prompt.md:5-14,22-29,45-55`; oracle `breadth-tasks/dining-philosophers/upstream/specifications/DiningPhilosophers/DiningPhilosophers.tla:120-155,177-230`; config `semantic-small.cfg:1-2` | Positive integer process ring, exact `"Loop"`/`"Eat"`/`"Think"` controls, state domains, and signatures are sufficient. |
| `ewd426-self-stabilizing-token-ring` | Pass | Prompt `breadth-tasks/ewd426-self-stabilizing-token-ring/prompt.md:5-12,19-25,44-51`; oracle `breadth-tasks/ewd426-self-stabilizing-token-ring/upstream/specifications/ewd426/TokenRing.tla:14-44`; config `semantic-small.cfg:1-3` | Exact zero-based node/value domains and all action signatures are stated. |
| `ewd840-ring-termination` | Needs fix | Prompt `breadth-tasks/ewd840-ring-termination/PROMPT.md:5-15,23-38,59-66`; oracle `breadth-tasks/ewd840-ring-termination/upstream/specifications/ewd840/EWD840.tla:15-39,57-102`; config `semantic-small.cfg:1-2` | Quote `"white"`/`"black"` and add `InitiateProbe`, `PassToken(i)`, `System`, `SendMsg(i)`, `Deactivate(i)`, `Environment`. |
| `kame-chunk-allocation` | Needs fix | Prompt `breadth-tasks/kame-chunk-allocation/prompt.md:5-26,37-57,78-96`; oracle `breadth-tasks/kame-chunk-allocation/upstream/kamepoolalloc/tests/tlaplus/ChunkAlloc_microscopic.tla:100-160,174-232`; config `semantic-small.cfg:1-7` | Add the source `PCs` set of fifteen exact strings, `NumWords,BitsPerWord >= 1`, and the source integer range for the nonnegative `MaxOps`/`opsLeft` budget. |
| `kame-chunk-claim-publication` | Needs fix | Prompt `breadth-tasks/kame-chunk-claim-publication/prompt.md:5-18,28-41,60-71`; oracle `breadth-tasks/kame-chunk-claim-publication/upstream/kamepoolalloc/tests/tlaplus/ChunkClaim.tla:64-101`; config `semantic-small.cfg:1` | State `FREE == "FREE"` and exact phase atoms `"idle"`, `"scanned"`, `"wrote"`, `"claimed"`, `"done"`. |
| `kame-separate-counts-orphan-chain` | Pass | Prompt `breadth-tasks/kame-separate-counts-orphan-chain/prompt.md:5-23,35-44,68-82`; oracle `breadth-tasks/kame-separate-counts-orphan-chain/upstream/kamepoolalloc/tests/tlaplus/OrphanChain_pathB.tla:62-111,118-189`; config `semantic-small.cfg:1-9` | Distinct node/sentinel constants, Boolean/natural controls, complete state, and signatures are explicit. |
| `kayadb-wal-crash-recovery` | Pass | Prompt `breadth-tasks/kayadb-wal-crash-recovery/prompt.md:5-18,26-37,56-65`; oracle `breadth-tasks/kayadb-wal-crash-recovery/upstream/spec/specs/wal/WalCrash.tla:21-69`; config `semantic-small.cfg:1` | Bounded record domain, exact `"running"`/`"recovered"` phases, and nullary actions are sufficient. |
| `peterson-lock-refinement` | Pass | Prompt `breadth-tasks/peterson-lock-refinement/prompt.md:5-13,22-32,49-57`; oracle `breadth-tasks/peterson-lock-refinement/upstream/specifications/locks_auxiliary_vars/Peterson.tla:14-41,46-109` | Exact two-process domain, Boolean/turn state, all pc literals, and action signatures are stated. |
| `resource-allocator-implementation` | Needs fix | Prompt `breadth-tasks/resource-allocator-implementation/prompt.md:5-15,27-32,58-70`; oracle `breadth-tasks/resource-allocator-implementation/upstream/specifications/allocator/AllocatorImplementation.tla:17-59,64-120`; config `semantic-small.cfg:1-3` | Add exact message type strings `"request"`, `"allocate"`, `"return"`, identify both constants as identifier sets, and state the source assumption that `Resources` is finite. |
| `reusable-thread-barrier-core` | Pass | Prompt `breadth-tasks/reusable-thread-barrier-core/PROMPT.md:5-12,20-25,42-50`; oracle `breadth-tasks/reusable-thread-barrier-core/upstream/specifications/barriers/Barrier.tla:9-37`; config `semantic-small.cfg:1` | Positive-numbered `1..N` processes, exact controls, and both action signatures are stated. |
| `spanning-tree-all-topologies` | Pass | Prompt `breadth-tasks/spanning-tree-all-topologies/prompt.md:5-15,22-27,47-54`; oracle `breadth-tasks/spanning-tree-all-topologies/upstream/specifications/SpanningTree/SpanTreeTest.tla:19-44`; config `semantic-small.cfg:1-4` | Node/root/bound types, variable edge topology, state domains, and operator signatures are sufficient. |
| `spanning-tree-topology` | Needs fix | Manifest `breadth-tasks/spanning-tree-topology/breadth-task.yaml:50`; prompt `breadth-tasks/spanning-tree-topology/prompt.md:5-35`; oracle `breadth-tasks/spanning-tree-topology/upstream/specifications/SpanningTree/SpanTree.tla:54-76,92-118`; config `semantic-small.cfg:1-5` | The tracked prompt is lowercase but the manifest names `PROMPT.md`, so delivery fails on case-sensitive filesystems. The prose also over-strengthens `Next`: the source may choose any distance from `dist[m]+1` through `dist[n]-1`. Fix the manifest path and state that inclusive source range. |
| `split-waitset-blocking-queue` | Needs fix | Prompt `breadth-tasks/split-waitset-blocking-queue/prompt.md:5-16,29-34,55-61`; oracle `breadth-tasks/split-waitset-blocking-queue/upstream/BlockingQueueSplit.tla:17-69`; config `semantic-small.cfg:1-4` | Add `RunningThreads`, `NotifyOther(ws)`, `Wait(ws,t)`, `Put(t,d)`, `Get(t)`, and exposed refinement operators `A`, `ASpec`. |
| `synchronous-termination-abstraction` | Needs fix | Prompt `breadth-tasks/synchronous-termination-abstraction/PROMPT.md:5-14,21-31,49-56`; oracle `breadth-tasks/synchronous-termination-abstraction/upstream/specifications/ewd840/SyncTerminationDetection.tla:11-53`; config `semantic-small.cfg:1-2` | Add exact signatures `Terminate(i)`, `Wakeup(i,j)`, and nullary `DetectTermination`. |
| `teaching-concurrency-simple-regular` | Needs fix | Prompt `breadth-tasks/teaching-concurrency-simple-regular/prompt.md:5-17,25-34,53-60`; oracle `breadth-tasks/teaching-concurrency-simple-regular/upstream/specifications/TeachingConcurrency/SimpleRegular.tla:74-108`; config `semantic-small.cfg:1` | Declare complete pc domain `"a1"`, `"a2"`, `"b"`, `"Done"` and exact initialization at `"a1"`. |
| `vsr-revisited` | Needs fix | Prompt `breadth-tasks/vsr-revisited/prompt.md:5-17,63-77`; oracle `breadth-tasks/vsr-revisited/upstream/vsr-revisited/paper/VSR.tla:91-151,157-217,287-323`; config `semantic-small.cfg:1-22` | Add source-derived types for replica/client integer intervals, natural bounds, status/message model values, `Nil` separation, and complete log/message record fields. |
| `vsr-view-change-assume-new-view-change` | Needs fix | Prompt `breadth-tasks/vsr-view-change-assume-new-view-change/prompt.md:5-17,60-74`; oracle `breadth-tasks/vsr-view-change-assume-new-view-change/upstream/vsr-revisited/paper/analysis/01-view-changes/VR_ASSUME_NEWVIEWCHANGE.tla:50-98,104-149`; config `semantic-small.cfg:1-13` | Add the same source-derived identifier, natural-bound, record, model-value, and `Nil` type appendix for this reduced variant. |
| `vsr-view-change-incremental-resend` | Needs fix | Prompt `breadth-tasks/vsr-view-change-incremental-resend/prompt.md:5-17,59-70`; oracle `breadth-tasks/vsr-view-change-incremental-resend/upstream/vsr-revisited/paper/analysis/01-view-changes/VR_INC_RESEND.tla:49-100,106-151`; config `semantic-small.cfg:1-13` | Add the source-derived type appendix and explicitly type `rep_recv_dvc` elements. |
| `yoyo-election-all-graphs` | Needs fix | Prompt `breadth-tasks/yoyo-election-all-graphs/prompt.md:5-12,19-24,39-43`; oracle `breadth-tasks/yoyo-election-all-graphs/upstream/specifications/YoYo/YoYoAllGraphs.tla:17-59,79-120`; config `semantic-small.cfg:1` | Declare exact phase/reply/kind atoms and enumerate `DownSource(n)`, `DownOther(n)`, `Down(n)`, `UpSource(n)`, `UpOther(n)`, `Up(n)` plus message-helper signatures. |

## Priority order

The corrections should be made before additional paid calibration in this
order:

1. **Blocker:** `spanning-tree-topology` has a case-mismatched manifest path
   and an over-strong transition sentence.
2. **High unfair-mismatch risk:** tasks with missing complete-state literals:
   Azure buffer pool, Azure COW B-tree, B-tree KV, Chameneos, EWD840, both
   KAME state-machine tasks, resource allocator, teaching regular registers,
   and Yo-Yo.
3. **High interface risk:** asyncio lock, both blocking queues, synchronous
   termination, CCF Raft, and Yo-Yo.
4. **Finite-domain risk:** abstract barrier, CCF Raft, resource allocator, and
   the three VSR tasks.

After clarification, each affected prompt should be re-audited from committed
bytes and its existing semantic gold candidate rerun. A passing gold oracle
does not prove prompt sufficiency; the audit asks whether an agent that never
saw the oracle was given enough exact representational information to produce
the compared state space.
