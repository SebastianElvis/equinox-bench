Reading additional input from stdin...
2026-07-25T15:19:15.026117Z ERROR codex_models_manager::cache: failed to load models cache: missing field `supports_reasoning_summaries` at line 88 column 5
OpenAI Codex v0.144.6
--------
workdir: /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo
model: gpt-5.6-sol
provider: openai
approval: never
sandbox: read-only
reasoning effort: medium
reasoning summaries: none
session id: 019f99db-f3bf-7fe3-8bf6-05fc45114ff3
--------
user
Follow-up to your review of the TLA-AgentBench paper design. I accepted your three factual corrections and fixed two of them in code:

- OFFICIAL_TOKEN_LIMIT was 20,000,000 while docs/HARNESS.md:176 names 250,000 the official accounting limit. Now 250,000. You were right that this had to be frozen before spending.
- Two CLI dispatch bugs (diagnose-task-candidate read args.wrapper, evaluate-task-semantics read args.candidate) would have made every semantic slot record an orchestration_error inside the container. Fixed with regression tests.
- Confirmed: the 6 evaluator-complete tasks all have semantic_validation: unknown and are disjoint from the 20 semantically validated tasks.

Now I need your agreement on scope. You said minimum 30 Tier-1 tasks, at least 20 non-canonical. Here is the measured cost of getting there, from a repo audit:

- Hidden checks are 0% mechanically generable. Check.tla is roughly 60 lines of per-task protocol semantics and it gates the .cfg files, which gate checks.yaml.
- Traces are 60-70% mechanical, mutants roughly 30% mechanical.
- None of the 20 candidate tasks has a golden spec. Authoring it is step 0 and is human.
- Each new evaluator package needs roughly 90-130 TLC invocations plus about one expert-day.
- Therefore 6 -> 30 is roughly 24 expert-days on one machine.

I also have assets you did not know about:
- examples/submissions/ contains independently written submissions for all 6 Tier-1 tasks (3 labelled "golden", 3 labelled "direct"). Scoring these through the full gate stack measures the evaluator's false-reject rate on expert solutions, which is exactly the construct-validity test you demanded in your answer 7 and your rejection criterion in answer 5. This costs no money and I can run it today.
- Each Tier-1 package already retains 12-14 semantic mutants with audited distinguishing traces. That is a measured false-accept rate against deliberately flawed solutions.

THE FORK. Choose one and defend it, or propose a better fourth option.

Option A. Reframe the paper as "artifact-first construction method + behavioral evaluator + 6-task pilot". Zero extra curation. Ships now. Your answer 1 says this is not a benchmark comparison paper.

Option B. Grow Tier 1 to about 30 using LLM agents to author the evaluator packages (hidden checks derived from upstream invariants, mutants generated mechanically, traces from the projected basis), with human review. Roughly 2-4 days of wall clock with parallel agents and serialized TLC. Concern: the evaluator artifacts would be authored by the same model families we evaluate. The repo already forbids model-authored UPSTREAM sources (admission rule 13) precisely to avoid circular evaluation.

Option C. Grow Tier 1 to about 15, prioritizing non-canonical and industrial sources only, and keep the 6 canonical ones as a declared contaminated development anchor that is reported separately and excluded from the headline.

SPECIFIC QUESTIONS:

1. Which option, and why? If B, does LLM-authored evaluator machinery create a circularity that a reviewer would reject, given that the golden transition system still comes byte-for-byte from upstream and the hidden checks are derived from upstream invariants? Where exactly is the line between acceptable mechanical assistance and circular evaluation?
2. Is 15 non-canonical Tier-1 tasks stronger or weaker than 30 mixed tasks of which 20 are non-canonical? Argue from statistical power AND from contamination.
3. If I run the expert-solution false-reject experiment and the evaluator rejects some expert submissions, is that a fatal construct-validity result or a publishable calibration finding? What rejection rate is the boundary?
4. The 6 Tier-1 tasks have semantic_validation: unknown, meaning no bidirectional-identity record exists between their golden spec and the pinned upstream root. How much does that undermine the claim "the golden spec preserves the upstream transition system"? Is producing those records a blocker before running any agent?
5. Given the 250,000-token official limit, is that budget adequate for an agentic TLA+ specification task with a model-checking feedback loop, or will it truncate most runs and turn the experiment into a measurement of budget exhaustion? What evidence should the pilot collect to settle this?

Be decisive. Under 900 words. Do not write code. Do not edit any file.
codex
I’ll re-check the current policy language and the relevant task/evaluator records, then give you a firm scope recommendation with explicit thresholds.
exec
/bin/zsh -lc "sed -n '1,260p' CONTRIBUTING.md && sed -n '130,230p' docs/HARNESS.md && sed -n '1,260p' docs/DATASET.md && rg -n \"semantic_validation|OFFICIAL_TOKEN_LIMIT|admission rule 13|model-authored|Tier-1|Tier 1\" . --glob '"'!results/**'"' --glob '"'!*.lock'"'" in /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo
 succeeded in 143ms:
./dataset/tasks/mvcc-transaction-termination/RATIONALE.md:38:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/mvcc-transaction-termination/RATIONALE.md:46:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/mvcc-transaction-termination/task.yaml:60:  semantic_validation: unknown
./dataset/tasks/cosmos-anomalies/RATIONALE.md:35:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/cosmos-anomalies/RATIONALE.md:43:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/saswap-succinct-atomic-swap/RATIONALE.md:44:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/saswap-succinct-atomic-swap/RATIONALE.md:52:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/raft-reconfiguration-joint-consensus/task.yaml:57:  semantic_validation: unknown
./dataset/tasks/snapshot-isolation-key-value-store/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/snapshot-isolation-key-value-store/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/saswap-succinct-atomic-swap/task.yaml:76:  semantic_validation: unknown
./dataset/tasks/raft-reconfiguration-joint-consensus/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/raft-reconfiguration-joint-consensus/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/snapshot-isolation-key-value-store/task.yaml:60:  semantic_validation: unknown
./dataset/tasks/readers-writers-lock/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/readers-writers-lock/RATIONALE.md:41:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/readers-writers-lock/task.yaml:51:  semantic_validation: unknown
./dataset/tasks/venice-leapfrog-divergence-detection/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/venice-leapfrog-divergence-detection/RATIONALE.md:40:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/dfinity-ledger-archive/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/dfinity-ledger-archive/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/venice-leapfrog-divergence-detection/task.yaml:58:  semantic_validation: unknown
./dataset/tasks/dfinity-ledger-archive/task.yaml:67:  semantic_validation: unknown
./dataset/tasks/synchronous-termination-apalache-instance/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/synchronous-termination-apalache-instance/RATIONALE.md:40:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/poison-pill-blocking-queue/RATIONALE.md:33:| `semantic_validation` | `satisfied` | the semantic contract passed exact bidirectional source identity. |
./dataset/tasks/poison-pill-blocking-queue/task.yaml:65:  semantic_validation: satisfied
./dataset/tasks/dining-philosophers/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/dining-philosophers/RATIONALE.md:41:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/dining-philosophers/task.yaml:45:  semantic_validation: unknown
./dataset/tasks/synchronous-termination-apalache-instance/task.yaml:50:  semantic_validation: unknown
./dataset/tasks/linux-qspinlock/RATIONALE.md:38:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/linux-qspinlock/RATIONALE.md:46:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/linux-qspinlock/RATIONALE.md:58:The source and prompt checks are complete. The `semantic_validation` property
./dataset/tasks/linux-qspinlock/task.yaml:53:  semantic_validation: unknown
./dataset/tasks/dfinity-ckbtc/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/dfinity-ckbtc/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/dfinity-ckbtc/task.yaml:71:  semantic_validation: unknown
./dataset/tasks/kame-chunk-claim-publication/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/kame-chunk-claim-publication/RATIONALE.md:41:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/kame-orphan-chain-adoption/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/kame-orphan-chain-adoption/RATIONALE.md:40:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/armonik-object-processing-3/RATIONALE.md:42:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/armonik-object-processing-3/RATIONALE.md:51:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/cometbft-light-client-detection/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/cometbft-light-client-detection/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/kame-chunk-claim-publication/task.yaml:62:  semantic_validation: unknown
./dataset/tasks/armonik-object-processing-3/task.yaml:119:  semantic_validation: unknown
./dataset/tasks/cometbft-light-client-detection/task.yaml:64:  semantic_validation: unknown
./dataset/tasks/kame-orphan-chain-adoption/task.yaml:62:  semantic_validation: unknown
./dataset/tasks/ewd687a-diffusing-termination/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/ewd687a-diffusing-termination/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/ewd687a-diffusing-termination/task.yaml:104:  semantic_validation: unknown
./dataset/tasks/bosco-one-step-core/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/bosco-one-step-core/RATIONALE.md:41:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/bosco-one-step-core/task.yaml:46:  semantic_validation: unknown
./dataset/tasks/nbacg-failure-sensitive-atomic-commit/RATIONALE.md:39:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/nbacg-failure-sensitive-atomic-commit/RATIONALE.md:47:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/nbacg-failure-sensitive-atomic-commit/task.yaml:50:  semantic_validation: unknown
./dataset/tasks/serverbox-task-scheduler/RATIONALE.md:33:| `semantic_validation` | `satisfied` | the semantic contract passed exact bidirectional source identity. |
./dataset/tasks/serverbox-task-scheduler/task.yaml:53:  semantic_validation: satisfied
./dataset/tasks/armonik-object-processing-1/RATIONALE.md:42:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/armonik-object-processing-1/RATIONALE.md:51:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/bully-leader-election/RATIONALE.md:38:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/bully-leader-election/RATIONALE.md:46:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/armonik-object-processing-1/task.yaml:98:  semantic_validation: unknown
./dataset/tasks/bully-leader-election/task.yaml:50:  semantic_validation: unknown
./dataset/tasks/cactus-double-buffer/RATIONALE.md:46:| `semantic_validation` | `satisfied` | the semantic contract passed exact bidirectional source identity. |
./dataset/tasks/sequence-ring-multicast/RATIONALE.md:47:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/sequence-ring-multicast/RATIONALE.md:55:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/sequence-ring-multicast/task.yaml:153:  semantic_validation: unknown
./dataset/tasks/cactus-double-buffer/task.yaml:60:  semantic_validation: satisfied
./dataset/tasks/evolv-bft-byzantine-core/RATIONALE.md:39:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/evolv-bft-byzantine-core/RATIONALE.md:47:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/evolv-bft-byzantine-core/task.yaml:51:  semantic_validation: unknown
./dataset/tasks/dfinity-ii-migration/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/dfinity-ii-migration/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/wasp-bracha-reliable-broadcast/RATIONALE.md:42:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/wasp-bracha-reliable-broadcast/RATIONALE.md:50:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/dfinity-ii-migration/task.yaml:51:  semantic_validation: unknown
./dataset/tasks/asyncio-lock-cancel-holder-bug/RATIONALE.md:33:| `semantic_validation` | `satisfied` | the semantic contract passed exact bidirectional source identity. |
./dataset/tasks/alpha-memory-llsc-barrier/RATIONALE.md:39:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/alpha-memory-llsc-barrier/RATIONALE.md:49:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/alpha-memory-llsc-barrier/task.yaml:50:  semantic_validation: unknown
./dataset/tasks/resource-allocator-refinement/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/resource-allocator-refinement/RATIONALE.md:41:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/resource-allocator-refinement/task.yaml:60:  semantic_validation: unknown
./dataset/tasks/wildfire-cache-coherence/RATIONALE.md:40:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/wildfire-cache-coherence/RATIONALE.md:50:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/dfinity-governance-ledger/RATIONALE.md:35:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/dfinity-governance-ledger/RATIONALE.md:44:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/peter-zeller-reliable-broadcast/RATIONALE.md:37:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/peter-zeller-reliable-broadcast/RATIONALE.md:46:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/dfinity-governance-ledger/task.yaml:62:  semantic_validation: unknown
./dataset/tasks/disruptor-spmc-apalache/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/disruptor-spmc-apalache/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/kafka-kraft-kip-996/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/kafka-kraft-kip-996/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/disruptor-spmc-apalache/task.yaml:54:  semantic_validation: unknown
./dataset/tasks/pull-raft/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/pull-raft/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/kafka-kraft-kip-996/task.yaml:56:  semantic_validation: unknown
./dataset/tasks/pull-raft/task.yaml:52:  semantic_validation: unknown
./dataset/tasks/wildfire-cache-coherence/task.yaml:51:  semantic_validation: unknown
./dataset/tasks/asyncio-lock-cancel-holder-bug/task.yaml:45:  semantic_validation: satisfied
./dataset/tasks/lamport-fast-mutual-exclusion/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/lamport-fast-mutual-exclusion/RATIONALE.md:41:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/lamport-fast-mutual-exclusion/task.yaml:54:  semantic_validation: unknown
./dataset/tasks/herlihy-wing-prophecy-queue/RATIONALE.md:45:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/herlihy-wing-prophecy-queue/RATIONALE.md:54:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/peter-zeller-reliable-broadcast/task.yaml:63:  semantic_validation: unknown
./dataset/tasks/herlihy-wing-prophecy-queue/task.yaml:51:  semantic_validation: unknown
./dataset/tasks/chang-roberts-election/RATIONALE.md:46:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/chang-roberts-election/RATIONALE.md:54:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/chang-roberts-election/task.yaml:115:  semantic_validation: unknown
./dataset/tasks/cartesi-optimistic-batch-recovery/RATIONALE.md:44:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/cartesi-optimistic-batch-recovery/RATIONALE.md:53:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/mpmc-condition-variable-queue/RATIONALE.md:38:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/mpmc-condition-variable-queue/RATIONALE.md:46:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/mpmc-condition-variable-queue/task.yaml:50:  semantic_validation: unknown
./dataset/tasks/cartesi-optimistic-batch-recovery/task.yaml:68:  semantic_validation: unknown
./dataset/tasks/btree-key-value-store-core/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/btree-key-value-store-core/RATIONALE.md:41:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/btree-key-value-store-core/task.yaml:46:  semantic_validation: unknown
./dataset/tasks/azure-bufferpool-wake-before-release-wedge/RATIONALE.md:50:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/azure-bufferpool-wake-before-release-wedge/RATIONALE.md:58:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/azure-bufferpool-wake-before-release-wedge/task.yaml:59:  semantic_validation: unknown
./dataset/tasks/zcash-pre-ai-block-synchronization/RATIONALE.md:45:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/zcash-pre-ai-block-synchronization/RATIONALE.md:53:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/zcash-pre-ai-block-synchronization/RATIONALE.md:63:scope, or checker option is changed. The `semantic_validation` property
./dataset/tasks/zcash-pre-ai-block-synchronization/task.yaml:67:  semantic_validation: unknown
./dataset/tasks/ccf-multi-node-consistency/RATIONALE.md:35:| `semantic_validation` | `satisfied` | the semantic contract passed exact bidirectional source identity. |
./dataset/tasks/bosco-byzantine-consensus/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/bosco-byzantine-consensus/RATIONALE.md:41:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/ccf-multi-node-consistency/task.yaml:113:  semantic_validation: satisfied
./dataset/tasks/bosco-byzantine-consensus/task.yaml:50:  semantic_validation: unknown
./dataset/tasks/spire-single-value-safety/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/spire-single-value-safety/RATIONALE.md:40:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/spire-single-value-safety/task.yaml:58:  semantic_validation: unknown
./dataset/tasks/simple-resource-allocator/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/simple-resource-allocator/RATIONALE.md:40:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/simple-resource-allocator/task.yaml:57:  semantic_validation: unknown
./dataset/tasks/single-lane-bridge-coordination/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/single-lane-bridge-coordination/RATIONALE.md:41:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/scheduling-resource-allocator/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/scheduling-resource-allocator/RATIONALE.md:41:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/scheduling-resource-allocator/task.yaml:57:  semantic_validation: unknown
./dataset/tasks/lamport-clocked-mutual-exclusion/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/lamport-clocked-mutual-exclusion/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/single-lane-bridge-coordination/task.yaml:51:  semantic_validation: unknown
./dataset/tasks/one-shot-primary-backup-replication/RATIONALE.md:40:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/one-shot-primary-backup-replication/RATIONALE.md:48:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/one-shot-primary-backup-replication/task.yaml:51:  semantic_validation: unknown
./dataset/tasks/bounded-btree-operations/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/bounded-btree-operations/RATIONALE.md:41:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/lamport-clocked-mutual-exclusion/task.yaml:51:  semantic_validation: unknown
./dataset/tasks/bounded-btree-operations/task.yaml:50:  semantic_validation: unknown
./dataset/tasks/kame-chunk-recycle-microscopic/RATIONALE.md:33:| `semantic_validation` | `satisfied` | the semantic contract passed exact bidirectional source identity. |
./dataset/tasks/kame-chunk-recycle-microscopic/task.yaml:61:  semantic_validation: satisfied
./dataset/tasks/fortress-rollback-input-queue/RATIONALE.md:40:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/fortress-rollback-input-queue/RATIONALE.md:48:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/wasp-bracha-reliable-broadcast/task.yaml:51:  semantic_validation: unknown
./dataset/tasks/fortress-rollback-input-queue/task.yaml:63:  semantic_validation: unknown
./dataset/tasks/authenticated-byzantine-broadcast/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/authenticated-byzantine-broadcast/RATIONALE.md:41:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/authenticated-byzantine-broadcast/task.yaml:127:  semantic_validation: unknown
./dataset/tasks/dfinity-subnet-splitting-v2/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/dfinity-subnet-splitting-v2/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/asynchronous-termination-abstraction/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/asynchronous-termination-abstraction/RATIONALE.md:41:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/dfinity-subnet-splitting-v2/task.yaml:111:  semantic_validation: unknown
./dataset/tasks/asynchronous-termination-abstraction/task.yaml:61:  semantic_validation: unknown
./dataset/tasks/etcd-raft-model-checking/RATIONALE.md:35:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/etcd-raft-model-checking/RATIONALE.md:44:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/etcd-raft-model-checking/task.yaml:118:  semantic_validation: unknown
./dataset/tasks/ring-credit-termination/RATIONALE.md:46:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/ring-credit-termination/RATIONALE.md:54:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/pduarte-refined-gossip/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/pduarte-refined-gossip/RATIONALE.md:41:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/ring-credit-termination/task.yaml:179:  semantic_validation: unknown
./dataset/tasks/hazmat-secret-store-recovery/RATIONALE.md:43:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/hazmat-secret-store-recovery/RATIONALE.md:50:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/pduarte-refined-gossip/task.yaml:53:  semantic_validation: unknown
./dataset/tasks/ccf-abstract-consensus/RATIONALE.md:35:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/ccf-abstract-consensus/RATIONALE.md:43:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/hazmat-secret-store-recovery/task.yaml:56:  semantic_validation: unknown
./dataset/tasks/ccf-abstract-consensus/task.yaml:99:  semantic_validation: unknown
./dataset/tasks/wasp-asynchronous-verifiable-secret-sharing/RATIONALE.md:44:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/wasp-asynchronous-verifiable-secret-sharing/RATIONALE.md:52:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/kame-chunk-allocation/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/kame-chunk-allocation/RATIONALE.md:41:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/wasp-asynchronous-verifiable-secret-sharing/task.yaml:61:  semantic_validation: unknown
./dataset/tasks/kame-chunk-allocation/task.yaml:61:  semantic_validation: unknown
./dataset/tasks/raft-and-fsync/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/raft-and-fsync/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/raft-and-fsync/task.yaml:52:  semantic_validation: unknown
./dataset/tasks/disruptor-mpmc/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/disruptor-mpmc/RATIONALE.md:41:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/kafka-consumer-group-kip-848/RATIONALE.md:35:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/kafka-consumer-group-kip-848/RATIONALE.md:44:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/disruptor-mpmc/task.yaml:59:  semantic_validation: unknown
./dataset/tasks/kafka-consumer-group-kip-848/task.yaml:94:  semantic_validation: unknown
./dataset/tasks/alpha-memory-load-store/task.yaml:50:  semantic_validation: unknown
./dataset/tasks/alpha-memory-load-store/RATIONALE.md:37:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/alpha-memory-load-store/RATIONALE.md:47:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/kame-separate-counts-orphan-chain/task.yaml:62:  semantic_validation: satisfied
./dataset/tasks/cometbft-proposer-based-timestamp/RATIONALE.md:33:| `semantic_validation` | `unknown` | a semantic validation record is not present. |
./dataset/tasks/cometbft-proposer-based-timestamp/RATIONALE.md:42:- `semantic_validation` is `unknown`: a semantic validation record is not present.
./dataset/tasks/cometbft-proposer-based-timestamp/task.yaml:64:  semantic_validation: unknown
./dataset/tasks/kame-separate-counts-orphan-chain/RATIONALE.md:33:| `semantic_validation` | `satisfied` | the semantic contract passed exact bidirectional source identity. |
./dataset/tasks/split-waitset-blocking-queue/task.yaml:59:  semantic_validation: unknown
./dataset/tasks/split-waitset-blocking-queue/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/split-waitset-blocking-queue/RATIONALE.md:41:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/chang-roberts-ring-election-checker/task.yaml:50:  semantic_validation: unknown
./dataset/tasks/chang-roberts-ring-election-checker/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/chang-roberts-ring-election-checker/RATIONALE.md:40:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/azure-bufferpool-singleflight-recovery/RATIONALE.md:33:| `semantic_validation` | `unknown` | the semantic validation record is incomplete. |
./dataset/tasks/azure-bufferpool-singleflight-recovery/RATIONALE.md:41:- `semantic_validation` is `unknown`: the semantic validation record is incomplete.
./dataset/tasks/azure-bufferpool-singleflight-recovery/task.yaml:58:  semantic_validation: unknown

exec
/bin/zsh -lc "rg -n -C 5 \"semantic_validation|bidirectional|Independent construction|Evaluator records|Release gate|generated LLM|model-authored\" docs/DATASET.md docs/HARNESS.md; rg -n \"OFFICIAL_TOKEN_LIMIT|250_000|20_000_000\" src tests docs; find examples/submissions -maxdepth 2 -type f | sort; rg -n \"evaluator_complete|tier|canonical|contamin\" dataset src docs tests --glob '*.yaml' --glob '*.py' --glob '*.md' | head -300" in /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo
 succeeded in 138ms:
tests/test_intake.py:231:def test_inventory_rejects_noncanonical_category_alias() -> None:
docs/HARNESS.md:306:Focused config-binding, semantic-engine, promotion, frontier-freezing, and
src/tla_agent_bench/dataset.py:78:            raise ValueError("property_names must use the canonical order")
docs/DATASET.md:78:contamination fingerprint, but contributes no new lineages.
docs/DATASET.md:86:conformance machinery, but its public prompts are too contaminated for direct
docs/DATASET.md:163:- obscure and industrial sources in addition to canonical examples;
docs/DATASET.md:858:necessary because a low lexical match does not prove semantic decontamination.
src/tla_agent_bench/executor/codex.py:66:            # nested macOS sandbox here: it canonicalizes /var and
docs/ARCHITECTURE.md:96:The boundary also protects the contamination controls. Opaque observable
dataset/tasks/paxos-model-checker/RATIONALE.md:9:It is a canonical consensus lineage with a mature upstream proof-oriented model and a finite TLC configuration.
dataset/tasks/nonblocking-atomic-commit-state-model/upstream/specifications/acp/README.md:5:Source: https://members.loria.fr/SMerz/talks/argentina2005/Charpentier/charpov/Teaching/CS-986/TLC/
dataset/tasks/ubisoft-task-scheduler/upstream/README.md:188:Task deadlines allow to implement any kinds of timeouts. For instance, send an HTTP request, and wakeup either when timeout happens or when the request is finished. The example uses task signal to demonstrate its most canonical purpose.
dataset/tasks/poison-apple-blocking-queue/upstream/BlockingQueue.swud.md:5:**Author:** Michel Charpentier (spec), adapted for SWUD by [Markus A. Kuppe]  
dataset/tasks/abstract-thread-barrier/RATIONALE.md:9:It provides the canonical synchronization abstraction and an explicit safety property that no process leaves while another remains outside.
dataset/tasks/poison-apple-blocking-queue/upstream/README.md:3:"](http://www.cs.unh.edu/~charpov/programming-tlabuffer.html) by [Michel Charpentier](http://www.cs.unh.edu/~charpov/).  I believe it all goes back to [Challenge 14](http://wiki.c2.com/?ExtremeProgrammingChallengeFourteen) of the c2 wiki.
dataset/tasks/poison-apple-blocking-queue/upstream/README.md:666:In the section ["Limitations of Model-Checking"](http://www.cs.unh.edu/~charpov/programming-tlabuffer.html), Michel Charpentier points out that ```BlockingQueue``` is deadlock-free under some configurations, but that model checking is not helpful with finding the underlying mathematical function.  This observation is true in general because we cannot ask TLC to compute the set of all configurations for which ```BlockingQueue``` is deadlock-free, but at least we can ask it to find as many data points as possible. From those data points, we can try to infer/learn the function.
dataset/tasks/ccf-raft-model-checking/RATIONALE.md:9:It contributes a production-maintained consensus artifact whose state and transition structure is much richer than textbook Raft. Its implementation-specific membership states and signing rules are useful contamination-resistant details for a hard NL-to-TLA+ task.
dataset/tasks/two-phase-commit-protocol/RATIONALE.md:9:It is the canonical coordinator-based commit baseline and enables direct comparison with non-blocking and Paxos-based commit protocols.
dataset/tasks/two-phase-commit-btm/RATIONALE.md:9:It adds adversarial coordinator behavior to the canonical commit baseline and tests whether the formalization preserves the artifact's changed trust assumptions.
dataset/tasks/safeatomic-checksum-sidecar/upstream/formal/README.md:61:   a single canonical run. To refresh them, run the script with the
dataset/tasks/cometbft-light-client-accountability/upstream/spec/light-client/accountability/README.md:29:**Q:** Should we distinguish agreement for validators and full nodes? The case where all correct validators agree on a block, but a correct full node decides on a different block seems to be slightly less severe than the case where two correct validators decide on different blocks. Still, if a contaminated full node becomes validator that may be problematic later on. Also it is not clear how gossiping is impaired if a contaminated full node is on a different branch.
dataset/tasks/cometbft-light-client-accountability/upstream/spec/light-client/accountability/README.md:55:As in this case we have two different blocks (both having the same right/no right to exist), a central system invariant (one block per height decided by correct validators) is violated. As full nodes are contaminated in this case, the contamination can spread also to light clients. However, even without breaking this system invariant, light clients can be subject to a fork:
dataset/tasks/cometbft-light-client-accountability/upstream/spec/light-client/accountability/README.md:82:F1-F3 may contaminate the state of full nodes (and even validators). Contaminated (but otherwise correct) full nodes may thus communicate faulty blocks to light clients.
dataset/tasks/cometbft-light-client-accountability/upstream/spec/light-client/accountability/README.md:103:In addition, without creating a fork on the main chain, light clients can be contaminated by more than a third of validators that are faulty and sign a forged header
dataset/tasks/cometbft-light-client-accountability/upstream/spec/light-client/accountability/README.md:121:contaminated by an attack if the blockchain itself violates its invariant (one block per height), that is, in case of a fork that leads to branching.
dataset/tasks/cometbft-light-client-accountability/upstream/spec/light-client/accountability/README.md:293:* To detect this, a node needs to see both, the forged header and the canonical header from the chain.
dataset/tasks/azure-engine-reclamation-recovery/RATIONALE.md:20:This is a storage-engine page lifecycle rather than a canonical recoverable
dataset/tasks/azure-cow-btree-crash-consistency/RATIONALE.md:18:canonical recoverable lock-free object.
dataset/tasks/parallel-misra-reachability/prompt.md:12:frontier. Per worker, `pc` is its control location, `u` is a selected frontier
dataset/tasks/parallel-misra-reachability/prompt.md:23:At `a(self)`, a worker selects/removes a frontier node or finishes if none
dataset/tasks/parallel-misra-reachability/prompt.md:41:`Refines` maps the union of shared and private frontier state to the
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/README.md:113:Process exit codes follow the R4 orchestrator contract: `0` clean shutdown, `10` restart (expect a recovery boot), `20` transient refusal (retry with backoff), `30` terminal (operator required — e.g. setup not complete, identity mismatch, canonical divergence), `1`/`101` unclassified/panic.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/README.md:252:cargo test --workspace --exclude canonical-test          # test (canonical-test needs libslirp)
dataset/tasks/safeatomic-atomic-visibility/upstream/formal/README.md:61:   a single canonical run. To refresh them, run the script with the
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:20:- **`BatchSubmitter`** ([`l1/submitter/worker.rs`](../../sequencer/src/l1/submitter/worker.rs)): makes L1 progress only — never checks danger. Productive ticks re-enter immediately; idle/transient ticks sleep `idle_poll_interval`. A pure `decide_submit_start` function folds observed L1 nonces over the scheduler-accepted frontier.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:52:A sealed `N'-1` sentinel was considered and rejected: a valid closed batch at `N'-1` is a legal cascade pivot, so a runtime cascade could invalidate it and leave the tree re-rooting at 0 (ABORTed by the unchanged contiguity trigger) — an unguarded reliance on "the frontier never drops to `N'-1`". The anchor has no such hidden dependency.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:108:Inclusion staleness determines the **gold frontier**: the set of batches the scheduler has accepted.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:116:Used by the danger threshold detector. The reference block (`current_safe_block`) is the same for all batches. **Monotonic within the valid path** -- earlier batches have smaller `first_frame_safe_block`, so larger difference. If the frontier batch is not stale by this measure, no batch is.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:147:- **Past MAX_WAIT**: all unresolved batches are guaranteed stale by L1 monotonicity (`inclusion_block >= current_safe_block >= safe_block + MAX_WAIT`). For closed unresolved batches, the L1 outcome no longer matters because every eventual inclusion is stale, but wallet-nonce slots may still need to be flushed (or naturally consumed) before recovery can reconstruct the scheduler frontier. For an aging open Tip, there is no L1-slot uncertainty at all, so startup recovery can invalidate it directly.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:159:Detecting staleness on Pending or Bronze submitted batches *before wallet-nonce uncertainty is resolved* is unsafe: a recovery batch can take the frontier's L1 slot via wallet-nonce mutual exclusion, preventing the scheduler from ever seeing the stale frontier, and allowing non-frontier dead batches to pass the nonce check. TLA+ model checking found this bug; see [`history/`](history/) for the counterexample.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:169:Define `DANGER_THRESHOLD = MAX_WAIT_BLOCKS - MARGIN`. When the frontier batch's current staleness (`current_safe_block - safe_block`) reaches `DANGER_THRESHOLD`, **trigger preemptive recovery**.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:182:Somewhere between those, we want to switch from "keep waiting" to "give up." The exact crossover is a Sorites question with no canonical answer, but two design pressures pin it:
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:224:Any batch past that gold frontier is **doomed**, in one of three concrete senses:
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:232:**Why isn't this just "stale"?** Under self-trust (we don't defend against malformed self-submissions), the *first* non-gold closed batch can only be Silver-stale or Pending. Nonce-mismatch is impossible at the frontier — nonces are contiguous on the valid path (`trg_enforce_nonce_contiguity`). But *downstream* batches past that first non-gold are typically Silver-fresh-poisoned: their inclusion-staleness was fine, but they were processed when expected was stuck at the poisoned nonce.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:240:After step 3 (flush) and step 4 (re-sync), the gold frontier is fresh. Run the atomic recovery transaction:
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:242:1. **Find the cascade pivot.** First try the closed pivot: first valid closed batch with `nonce >= frontier_nonce`. By the contiguity invariant, this batch's nonce is exactly `frontier_nonce`. If one exists, cascade from it.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:245:4. **Open recovery batch**: parent is the last valid ancestor (`MAX(batch_index) FROM valid_batches` after the cascade). Nonce is structurally `parent.nonce + 1`, which equals `frontier_nonce` — the scheduler's `expected_nonce`. Re-drain direct inputs from the invalidated batches via the `MAX(safe_input_index) + 1` query over `valid_sequenced_l2_txs`.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:251:The `RecoverTip` action is dispatched when `check_danger` returns `TipInDanger(idx)`: no closed batch is past the gold frontier in the danger zone, but the open Tip's first frame has aged past `danger_threshold`. **No flush ran** — the Tip has no L1 footprint, so there's nothing to flush.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:277:An earlier design considered using `MAX_WAIT_BLOCKS` as the cascade threshold even in the post-flush path: only invalidate the frontier if its `current_safe_block - first_frame.safe_block ≥ MAX_WAIT`. The intuition was to preserve soft confirmations when re-submission could still land fresh.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:281:1. Frontier batch has `current_staleness ∈ [danger_threshold, MAX_WAIT)`. Detector trips, flush runs.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:283:3. Submitter wakes up, resubmits the Pending frontier (and any non-gold closed batches) at fresh wallet-nonce slots. They enter the mempool.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:284:4. Detector polls again. Frontier age has barely moved (or not at all — safe head advances at ~1 block per 12s); still above `danger_threshold`. Detector trips again.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:352:**Cockroach recovery** is the catastrophe path — the local DB is lost or has diverged (`CanonicalDivergence`, [I15](../invariants.md)). There is no tree to cascade; the operator wipes the DB and rebuilds canonical logical state from a trusted checkpoint plus L1. It is an operator-driven, one-shot `setup` mode, not a runtime action. The summary:
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:360:During recovery the gold frontier (`safe_accepted_batches`) population is **deferred** (`FrontierMode::DeferUntilAnchorSet`): the tree is empty until fill, so simulating acceptance against it would flag every L1 batch as foreign and freeze the frontier ([I15](../invariants.md)). It is populated on `run`'s first sync — once the anchor `N'` is set — so the folded `< N'` history is skipped as trusted collapsed history. `N` is **trusted checkpoint metadata**, not re-verified at recovery time: a wrong-low `N` surfaces at `run` via the content-identity check, but a wrong-high `N` does not — sound because a sequencer-produced finalized dump cannot carry a wrong `N` by construction (see [`cockroach.md`](cockroach.md#data-dictionary) for the full trust boundary). Recovery is a **strict one-shot**: it refuses (terminal) on a DB that is already set up — the model is "wipe and re-run", and a crash before the `setup_complete` marker re-runs cleanly (the fill is idempotent).
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:371:`canonical_divergence` marker atomically with the sync, freezes the
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:372:acceptance frontier, and `check_danger` reports `CanonicalDivergence`
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:380:mismatch means canonical state contains executed effects with no reliable
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:396:5. **The accepted-frontier cache persists acceptances, not scan progress.** `safe_accepted_batches` stores the scheduler-accepted prefix and resumes from the latest accepted safe input. Rejected batch-submitter inputs after that frontier can be rescanned on later safe-head syncs until a later batch is accepted. This is a performance tradeoff, not a correctness bug: recovery batches can reuse a scheduler nonce after earlier rejected rows, so a separate persistent scan cursor would need careful nonce-reuse tests before being introduced.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:400:The recovery design is verified with bounded TLA+ model checking. The canonical spec is [`preemptive.tla`](preemptive.tla). An alternative optimistic design is preserved in [`history/optimistic.tla`](history/optimistic.tla).
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:406:Models the core slot-level mechanics of preemptive recovery. At every `w_nonce` slot, L1 non-deterministically includes the spine batch OR a flush no-op (killing the batch). This covers the case where the frontier batch itself is killed during flush. The model also treats the open Tip's `safe_block` as meaningful, so it can explicitly recover an aging Tip that has no L1 footprint yet.
dataset/tasks/cartesi-preemptive-batch-recovery/upstream/docs/recovery/README.md:408:The model is a **safety over-approximation for the actions it shares with the implementation**: it allows `AdvanceTip` and `SubmitBatch` to interleave freely with recovery, which the real protocol prevents (the sequencer goes offline). This makes the proof stronger -- if `ZombieSafety` holds under more interleavings, it holds under fewer. However, the over-approximation claim does **not** hold action-for-action — two implementation actions sit *outside* the model's transition set: (1) the model discards an aging Tip only at `MAX_WAIT_BLOCKS`, while the implementation invalidates at `danger_threshold` (= `MAX_WAIT − MARGIN`); (2) the model's `Resolve` has no case for a killed-Pending frontier (it relies on resubmission until the frontier is Silver), while `recover_post_flush` cascades killed Pendings unconditionally. For those actions the implementation's enabled transitions are a *superset* of the model's, so TLC has not explored them; their safety rests on external arguments (an open Tip and a killed Pending have no L1/scheduler state to disagree with). The model also does not verify the full sequential protocol phases (cutover, flush, wait, recover, resume) described above; in particular, the startup decision of whether a closed unresolved batch must flush before recovery remains an external argument layered on top of the slot-level proof.
dataset/tasks/safra-asynchronous-termination/upstream/specifications/ewd998/EWD998ChanTrace.md:32:A fundamental problem of distributed systems is the absence of a global clock, which is why the trace/log file may be causally unordered. For example, the receiver of a message might log the receipt of a message before the sender logs the corresponding send event. The canonical solution in distributed systems is a vector clock, which is modeled in EWD998ChanID to interface with ShiViz (https://bestchai.bitbucket.io/shiviz).
dataset/tasks/serverbox-mcsp-queue/upstream/README.md:193:Task deadlines allow to implement any kinds of timeouts. For instance, send an HTTP request, and wakeup either when timeout happens or when the request is finished. The example uses task signal to demonstrate its most canonical purpose.
dataset/tasks/serverbox-task-scheduler/upstream/README.md:193:Task deadlines allow to implement any kinds of timeouts. For instance, send an HTTP request, and wakeup either when timeout happens or when the request is finished. The example uses task signal to demonstrate its most canonical purpose.
dataset/tasks/ewd840-ring-termination/RATIONALE.md:9:It is a canonical safety-and-liveness task involving process colors, token state, message accounting, and a refinement to synchronous termination detection.
dataset/tasks/nonblocking-atomic-commit/upstream/specifications/acp/README.md:5:Source: https://members.loria.fr/SMerz/talks/argentina2005/Charpentier/charpov/Teaching/CS-986/TLC/
dataset/tasks/bounded-blocking-queue/upstream/BlockingQueue.swud.md:5:**Author:** Michel Charpentier (spec), adapted for SWUD by [Markus A. Kuppe]  
dataset/tasks/bounded-blocking-queue/upstream/README.md:3:"](http://www.cs.unh.edu/~charpov/programming-tlabuffer.html) by [Michel Charpentier](http://www.cs.unh.edu/~charpov/).  I believe it all goes back to [Challenge 14](http://wiki.c2.com/?ExtremeProgrammingChallengeFourteen) of the c2 wiki.
dataset/tasks/bounded-blocking-queue/upstream/README.md:666:In the section ["Limitations of Model-Checking"](http://www.cs.unh.edu/~charpov/programming-tlabuffer.html), Michel Charpentier points out that ```BlockingQueue``` is deadlock-free under some configurations, but that model checking is not helpful with finding the underlying mathematical function.  This observation is true in general because we cannot ask TLC to compute the set of all configurations for which ```BlockingQueue``` is deadlock-free, but at least we can ask it to find as many data points as possible. From those data points, we can try to infer/learn the function.
dataset/tasks/multiple-consumer-single-producer-queue/upstream/README.md:188:Task deadlines allow to implement any kinds of timeouts. For instance, send an HTTP request, and wakeup either when timeout happens or when the request is finished. The example uses task signal to demonstrate its most canonical purpose.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/README.md:113:Process exit codes follow the R4 orchestrator contract: `0` clean shutdown, `10` restart (expect a recovery boot), `20` transient refusal (retry with backoff), `30` terminal (operator required — e.g. setup not complete, identity mismatch, canonical divergence), `1`/`101` unclassified/panic.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/README.md:252:cargo test --workspace --exclude canonical-test          # test (canonical-test needs libslirp)
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/history/README.md:15:Both designs share a critical constraint: **recovery must wait for the frontier batch to be Silver before cascade-invalidating.**
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/history/README.md:36:The fix: only detect staleness when the frontier is Silver (safe on L1, immutable). The scheduler is guaranteed to see it before any recovery batch.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/history/README.md:42:**Both designs wait.** Any recovery design must wait for the frontier to become Silver before cascading. In the optimistic design, the sequencer keeps issuing soft confirmations during this wait -- confirmations that will be invalidated when the cascade fires. In the preemptive design, the sequencer goes offline before the cascade, so no doomed soft confirmations are issued.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:20:- **`BatchSubmitter`** ([`l1/submitter/worker.rs`](../../sequencer/src/l1/submitter/worker.rs)): makes L1 progress only — never checks danger. Productive ticks re-enter immediately; idle/transient ticks sleep `idle_poll_interval`. A pure `decide_submit_start` function folds observed L1 nonces over the scheduler-accepted frontier.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:52:A sealed `N'-1` sentinel was considered and rejected: a valid closed batch at `N'-1` is a legal cascade pivot, so a runtime cascade could invalidate it and leave the tree re-rooting at 0 (ABORTed by the unchanged contiguity trigger) — an unguarded reliance on "the frontier never drops to `N'-1`". The anchor has no such hidden dependency.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:108:Inclusion staleness determines the **gold frontier**: the set of batches the scheduler has accepted.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:116:Used by the danger threshold detector. The reference block (`current_safe_block`) is the same for all batches. **Monotonic within the valid path** -- earlier batches have smaller `first_frame_safe_block`, so larger difference. If the frontier batch is not stale by this measure, no batch is.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:147:- **Past MAX_WAIT**: all unresolved batches are guaranteed stale by L1 monotonicity (`inclusion_block >= current_safe_block >= safe_block + MAX_WAIT`). For closed unresolved batches, the L1 outcome no longer matters because every eventual inclusion is stale, but wallet-nonce slots may still need to be flushed (or naturally consumed) before recovery can reconstruct the scheduler frontier. For an aging open Tip, there is no L1-slot uncertainty at all, so startup recovery can invalidate it directly.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:159:Detecting staleness on Pending or Bronze submitted batches *before wallet-nonce uncertainty is resolved* is unsafe: a recovery batch can take the frontier's L1 slot via wallet-nonce mutual exclusion, preventing the scheduler from ever seeing the stale frontier, and allowing non-frontier dead batches to pass the nonce check. TLA+ model checking found this bug; see [`history/`](history/) for the counterexample.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:169:Define `DANGER_THRESHOLD = MAX_WAIT_BLOCKS - MARGIN`. When the frontier batch's current staleness (`current_safe_block - safe_block`) reaches `DANGER_THRESHOLD`, **trigger preemptive recovery**.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:182:Somewhere between those, we want to switch from "keep waiting" to "give up." The exact crossover is a Sorites question with no canonical answer, but two design pressures pin it:
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:224:Any batch past that gold frontier is **doomed**, in one of three concrete senses:
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:232:**Why isn't this just "stale"?** Under self-trust (we don't defend against malformed self-submissions), the *first* non-gold closed batch can only be Silver-stale or Pending. Nonce-mismatch is impossible at the frontier — nonces are contiguous on the valid path (`trg_enforce_nonce_contiguity`). But *downstream* batches past that first non-gold are typically Silver-fresh-poisoned: their inclusion-staleness was fine, but they were processed when expected was stuck at the poisoned nonce.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:240:After step 3 (flush) and step 4 (re-sync), the gold frontier is fresh. Run the atomic recovery transaction:
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:242:1. **Find the cascade pivot.** First try the closed pivot: first valid closed batch with `nonce >= frontier_nonce`. By the contiguity invariant, this batch's nonce is exactly `frontier_nonce`. If one exists, cascade from it.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:245:4. **Open recovery batch**: parent is the last valid ancestor (`MAX(batch_index) FROM valid_batches` after the cascade). Nonce is structurally `parent.nonce + 1`, which equals `frontier_nonce` — the scheduler's `expected_nonce`. Re-drain direct inputs from the invalidated batches via the `MAX(safe_input_index) + 1` query over `valid_sequenced_l2_txs`.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:251:The `RecoverTip` action is dispatched when `check_danger` returns `TipInDanger(idx)`: no closed batch is past the gold frontier in the danger zone, but the open Tip's first frame has aged past `danger_threshold`. **No flush ran** — the Tip has no L1 footprint, so there's nothing to flush.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:277:An earlier design considered using `MAX_WAIT_BLOCKS` as the cascade threshold even in the post-flush path: only invalidate the frontier if its `current_safe_block - first_frame.safe_block ≥ MAX_WAIT`. The intuition was to preserve soft confirmations when re-submission could still land fresh.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:281:1. Frontier batch has `current_staleness ∈ [danger_threshold, MAX_WAIT)`. Detector trips, flush runs.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:283:3. Submitter wakes up, resubmits the Pending frontier (and any non-gold closed batches) at fresh wallet-nonce slots. They enter the mempool.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:284:4. Detector polls again. Frontier age has barely moved (or not at all — safe head advances at ~1 block per 12s); still above `danger_threshold`. Detector trips again.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:352:**Cockroach recovery** is the catastrophe path — the local DB is lost or has diverged (`CanonicalDivergence`, [I15](../invariants.md)). There is no tree to cascade; the operator wipes the DB and rebuilds canonical logical state from a trusted checkpoint plus L1. It is an operator-driven, one-shot `setup` mode, not a runtime action. The summary:
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:360:During recovery the gold frontier (`safe_accepted_batches`) population is **deferred** (`FrontierMode::DeferUntilAnchorSet`): the tree is empty until fill, so simulating acceptance against it would flag every L1 batch as foreign and freeze the frontier ([I15](../invariants.md)). It is populated on `run`'s first sync — once the anchor `N'` is set — so the folded `< N'` history is skipped as trusted collapsed history. `N` is **trusted checkpoint metadata**, not re-verified at recovery time: a wrong-low `N` surfaces at `run` via the content-identity check, but a wrong-high `N` does not — sound because a sequencer-produced finalized dump cannot carry a wrong `N` by construction (see [`cockroach.md`](cockroach.md#data-dictionary) for the full trust boundary). Recovery is a **strict one-shot**: it refuses (terminal) on a DB that is already set up — the model is "wipe and re-run", and a crash before the `setup_complete` marker re-runs cleanly (the fill is idempotent).
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:371:`canonical_divergence` marker atomically with the sync, freezes the
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:372:acceptance frontier, and `check_danger` reports `CanonicalDivergence`
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:380:mismatch means canonical state contains executed effects with no reliable
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:396:5. **The accepted-frontier cache persists acceptances, not scan progress.** `safe_accepted_batches` stores the scheduler-accepted prefix and resumes from the latest accepted safe input. Rejected batch-submitter inputs after that frontier can be rescanned on later safe-head syncs until a later batch is accepted. This is a performance tradeoff, not a correctness bug: recovery batches can reuse a scheduler nonce after earlier rejected rows, so a separate persistent scan cursor would need careful nonce-reuse tests before being introduced.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:400:The recovery design is verified with bounded TLA+ model checking. The canonical spec is [`preemptive.tla`](preemptive.tla). An alternative optimistic design is preserved in [`history/optimistic.tla`](history/optimistic.tla).
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:406:Models the core slot-level mechanics of preemptive recovery. At every `w_nonce` slot, L1 non-deterministically includes the spine batch OR a flush no-op (killing the batch). This covers the case where the frontier batch itself is killed during flush. The model also treats the open Tip's `safe_block` as meaningful, so it can explicitly recover an aging Tip that has no L1 footprint yet.
dataset/tasks/cartesi-optimistic-batch-recovery/upstream/docs/recovery/README.md:408:The model is a **safety over-approximation for the actions it shares with the implementation**: it allows `AdvanceTip` and `SubmitBatch` to interleave freely with recovery, which the real protocol prevents (the sequencer goes offline). This makes the proof stronger -- if `ZombieSafety` holds under more interleavings, it holds under fewer. However, the over-approximation claim does **not** hold action-for-action — two implementation actions sit *outside* the model's transition set: (1) the model discards an aging Tip only at `MAX_WAIT_BLOCKS`, while the implementation invalidates at `danger_threshold` (= `MAX_WAIT − MARGIN`); (2) the model's `Resolve` has no case for a killed-Pending frontier (it relies on resubmission until the frontier is Silver), while `recover_post_flush` cascades killed Pendings unconditionally. For those actions the implementation's enabled transitions are a *superset* of the model's, so TLC has not explored them; their safety rests on external arguments (an open Tip and a killed Pending have no L1/scheduler state to disagree with). The model also does not verify the full sequential protocol phases (cutover, flush, wait, recover, resume) described above; in particular, the startup decision of whether a closed unresolved batch must flush before recovery remains an external argument layered on top of the slot-level proof.
dataset/tasks/asynchronous-termination-abstraction/upstream/specifications/ewd998/EWD998ChanTrace.md:32:A fundamental problem of distributed systems is the absence of a global clock, which is why the trace/log file may be causally unordered. For example, the receiver of a message might log the receipt of a message before the sender logs the corresponding send event. The canonical solution in distributed systems is a vector clock, which is modeled in EWD998ChanID to interface with ShiViz (https://bestchai.bitbucket.io/shiviz).
dataset/tasks/lamport-clocked-mutual-exclusion/RATIONALE.md:9:It is a canonical clock-based mutual-exclusion protocol with both bounded TLC configurations and a machine-checked proof lineage.
dataset/tasks/ring-credit-termination/upstream/specifications/ewd998/EWD998ChanTrace.md:32:A fundamental problem of distributed systems is the absence of a global clock, which is why the trace/log file may be causally unordered. For example, the receiver of a message might log the receipt of a message before the sender logs the corresponding send event. The canonical solution in distributed systems is a vector clock, which is modeled in EWD998ChanID to interface with ShiViz (https://bestchai.bitbucket.io/shiviz).
dataset/tasks/aiorwlock-current-production/RATIONALE.md:64:line, `Init == LockInit`, so the scorer can find the benchmark's canonical
dataset/tasks/aiorwlock-current-production/RATIONALE.md:74:private check suite. Full curation must add those, plus a canonical `Safety`
dataset/tasks/fortress-rollback-input-queue/upstream/docs/architecture.md:516:window, checksum interval, protocol feature bits, and a canonical FNV-1a
dataset/tasks/poison-pill-blocking-queue/upstream/BlockingQueue.swud.md:5:**Author:** Michel Charpentier (spec), adapted for SWUD by [Markus A. Kuppe]  
dataset/tasks/fortress-rollback-input-queue/upstream/specs/tla/README.md:206:**fails over** when the canonical host disconnects; this spec models the
dataset/tasks/fortress-rollback-input-queue/upstream/specs/tla/README.md:230:  lagging host that becomes canonical via failover but never witnessed the drop
dataset/tasks/fortress-rollback-input-queue/upstream/specs/tla/README.md:232:  stale-lagging-canonical (failover) guarantee; the within-cycle/cross-cycle
dataset/tasks/fortress-rollback-input-queue/upstream/specs/tla/README.md:308:**Scope (honest):** host failover / canonical oscillation is **out of scope**
dataset/tasks/fortress-rollback-input-queue/upstream/specs/tla/README.md:310:canonical is the fixed `Min(HOSTS)`. This is deliberate but **not** because
dataset/tasks/fortress-rollback-input-queue/upstream/specs/tla/README.md:314:becomes canonical after the first host — holding a later drop — leaves, and its
dataset/tasks/fortress-rollback-input-queue/upstream/specs/tla/README.md:317:per-frame *committed input values* (from the canonical's frame-indexed snapshots,
dataset/tasks/fortress-rollback-input-queue/upstream/specs/tla/README.md:824:| `SpectatorFailover.cfg` | HOSTS={1,2,3}, MAX_FRAME=3, NULL_FRAME=999 (no symmetry — canonical=min(live), liveness) | ~96,800 distinct states (~446,000 generated), ~6s single worker |
dataset/tasks/fortress-rollback-input-queue/upstream/specs/tla/README.md:825:| `SpectatorReactivationEpoch.cfg` | HOSTS={1,2}, MAX_FRAME=2, NULL_FRAME=999, MAXGEN=3, FIX_MODE="Epoch" (no symmetry — canonical=min(HOSTS)) | ~10,900 distinct states (~92,700 generated), ~3s single worker |
dataset/tasks/fortress-rollback-input-queue/upstream/specs/tla/README.md:920:| `SpectatorFailover` | `src/sessions/p2p_spectator_session.rs` (`merge_connection_status`, `converged_drop_status`, `converge_latched_drop_status`, `reactivation_provenance`, `witness_host_drop_reports`, `consume_drop_witnesses`, `witness_adopted_drop`, `commit_canonical_snapshot`, `host_drop_witness`, `host_connect_status`) |
dataset/tasks/poison-pill-blocking-queue/upstream/README.md:3:"](http://www.cs.unh.edu/~charpov/programming-tlabuffer.html) by [Michel Charpentier](http://www.cs.unh.edu/~charpov/).  I believe it all goes back to [Challenge 14](http://wiki.c2.com/?ExtremeProgrammingChallengeFourteen) of the c2 wiki.
dataset/tasks/poison-pill-blocking-queue/upstream/README.md:666:In the section ["Limitations of Model-Checking"](http://www.cs.unh.edu/~charpov/programming-tlabuffer.html), Michel Charpentier points out that ```BlockingQueue``` is deadlock-free under some configurations, but that model checking is not helpful with finding the underlying mathematical function.  This observation is true in general because we cannot ask TLC to compute the set of all configurations for which ```BlockingQueue``` is deadlock-free, but at least we can ask it to find as many data points as possible. From those data points, we can try to infer/learn the function.
dataset/tasks/herlihy-wing-prophecy-queue/RATIONALE.md:13:The queue is a canonical example where linearizability cannot be established
dataset/tasks/split-waitset-blocking-queue/upstream/BlockingQueue.swud.md:5:**Author:** Michel Charpentier (spec), adapted for SWUD by [Markus A. Kuppe]  
dataset/tasks/split-waitset-blocking-queue/upstream/README.md:3:"](http://www.cs.unh.edu/~charpov/programming-tlabuffer.html) by [Michel Charpentier](http://www.cs.unh.edu/~charpov/).  I believe it all goes back to [Challenge 14](http://wiki.c2.com/?ExtremeProgrammingChallengeFourteen) of the c2 wiki.
dataset/tasks/split-waitset-blocking-queue/upstream/README.md:666:In the section ["Limitations of Model-Checking"](http://www.cs.unh.edu/~charpov/programming-tlabuffer.html), Michel Charpentier points out that ```BlockingQueue``` is deadlock-free under some configurations, but that model checking is not helpful with finding the underlying mathematical function.  This observation is true in general because we cannot ask TLC to compute the set of all configurations for which ```BlockingQueue``` is deadlock-free, but at least we can ask it to find as many data points as possible. From those data points, we can try to infer/learn the function.
dataset/tasks/hazmat-secret-store-recovery/upstream/tla/README.md:21:| 5 | `MC_Tier3LaunchContainment` | `05_tier3_launch_containment.md` | Tier 3 host-side mount planning, gating, and policy-before-launch ordering | **High** |
dataset/tasks/hazmat-secret-store-recovery/upstream/tla/README.md:22:| 6 | `MC_TierPolicyEquivalence` | `06_tier2_tier3_effective_policy_equivalence.md` | Canonical Tier 2/Tier 3 core containment equivalence and intentional exact-identity breaks | **High** |
dataset/tasks/hazmat-secret-store-recovery/upstream/README.md:221:- **Docker support is real, but selective.** Private-daemon Docker workflows can use Docker Sandbox mode through every harness entrypoint, plus `hazmat shell` and `hazmat exec`. Shared host-daemon workflows stay code-only by default. See [docs/tier3-docker-sandboxes.md](docs/tier3-docker-sandboxes.md) and [docs/shared-daemon-projects.md](docs/shared-daemon-projects.md).
dataset/tasks/hazmat-secret-store-recovery/upstream/README.md:351:| [docs/overview.md](docs/overview.md) | Which tier to use, and when |
dataset/tasks/hazmat-secret-store-recovery/upstream/README.md:358:| [docs/community.md](docs/community.md) | Support tiers, ownership model, sponsor lanes, and contribution surfaces |

codex
The policy makes the key distinction sharper than task count alone: `semantic_validation` is the evidence for exact upstream identity, while `evaluator_validation` only proves that the private package is complete. I’m treating those as separate publication gates.
exec
/bin/zsh -lc "sed -n '720,875p' docs/DATASET.md; sed -n '1,115p' docs/HARNESS.md; find examples/submissions -maxdepth 3 -type f -print | sort; rg -l \"evaluator_validation: satisfied\" dataset/tasks/*/task.yaml | sort | while read f; do printf '%s ' \""'$(basename "$(dirname "$f")")"; rg "semantic_validation:|evaluator_validation:" "$f" | tr '"'\\n' ' '; printf '\\n'; done" in /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo
 succeeded in 0ms:
assumptions, claimed properties, and degree of public TLA+ exposure. Record
`not_satisfied` when records show a suitability defect. Record `unknown`
when the source lacks sufficient records. Keep the reason in the generated
property observation.

Record the result of each suitability check in the five dataset properties.
Experiments select tasks with direct property filters. The project does not
use one admission score or one qualified state.

### Independent construction

1. Expert A creates `dataset/tasks/<task>/task.yaml` and writes the golden spec.
2. Expert B checks every initial state, transition, assumption, and property
   against the primary source.
3. Expert C adjudicates every disagreement.
4. Freeze the golden spec before a different curator writes the prompt.
5. Use the prompt sections Model, State, Communication, Transitions, Faults,
   Fairness, Properties, Observable Interface, and Deliverables.
6. Do not include pseudocode, TLA+ fragments, citations, protocol names, or
   distinctive identifiers in a scored prompt.
7. Add a curator-only `RATIONALE.md`. Use the exact sections `Summary`, `Why
   selected`, `Criteria`, `Records`, and `Source record`. Use the fixed bold
   labels from the template. Explain what the task models. Explain what
   capability it adds to the dataset. Describe the source-grounded criteria,
   near-miss semantics, finite scope, and abstraction assumptions. Record the
   source and license basis. Run `uv run tlacurator sync` to create
   the generated records text. Do not edit generated text between its
   markers. The file is required by package validation. The runner never
   copies it into the agent workspace.

### Abstraction soundness audit

A finite golden spec may omit implementation detail, but it must not silently
change which histories are legal. Before you freeze a golden spec, record the
linearization point or temporal interpretation of every operation result and
every abstract-history update. Then exercise overlapping operations where a
physical reservation precedes a delayed data access, another operation
overtakes it, and one participant stops. Check both the physical state and the
abstract history at every return action.

In particular:

- do not equate occupied physical cells with logical queue contents unless the
  source proves that relationship under pending reservations;
- represent committed-but-not-yet-returned operations explicitly when they can
  justify a later empty or failure result;
- do not update an abstract FIFO only at a convenient physical action if the
  source permits a different linearization ordering;
- do not collapse several hazard, era, epoch, or reference-count slots into
  one scalar reservation when a thread may retain several protected objects;
- preserve source-distinct parent, target, helper, and handoff reservations
  whenever reclamation scans observe them separately; and
- treat environment admission guards, such as bounded capacity or a finite
  allocator, as explicit scope assumptions rather than protocol transitions.

For each such abstraction, retain at least one positive overlapping trace and
one near-miss negative trace. If the source proof relies on completing a
pending invocation in a history extension, the golden spec must carry enough
observable or hidden history to validate that completion; a cardinality-only
invariant is not sufficient to validate the completion.

### Evaluator records

Set `evaluator_validation` to `satisfied` only when a task has three validated
finite configurations, at least 20 positive traces, at least 20 negative
traces, at least 12 retained non-equivalent mutants, and machine-generated
records that each retained mutant is distinguished. A liveness task also
needs at least four fairness or lasso cases.

Every liveness task must also test the candidate-authored `Spec` directly.
An evaluator-defined `FairSpec` is useful for controlled positive and negative
lassos, but it does not prove that the submission declared the required
fairness. Add hidden checks with `SPECIFICATION Spec` for both the required
progress property and a `HiddenRequiredFairness` formula built from the
candidate's exposed actions. Retain an omitted-fairness mutant that fails this
candidate-level check. When weak rather than strong fairness is semantically
required, add a bounded behavior admitted by weak fairness but excluded by
blanket strong fairness; if no such discriminator finishes within task limits,
record that evaluator gap instead of claiming exact fairness equivalence.

Use reachability checks for positive witnesses: define a hidden predicate that
recognizes completion and ask TLC to disprove its negation. Use invariants or
temporal properties for negative witnesses. Full trace constraints should use a
hidden monitor module and existentially ignore candidate auxiliary state.

Hidden modules may reference only constants, variables, actions, and required
operators in the observable API, standard or supplied modules, and operators
they define themselves. They must not rely on convenient golden spec helpers such
as a private variable tuple, threshold alias, or role-set alias. Audit that
boundary against a generated minimal candidate before collecting records:

```sh
uv run tlacurator audit-evaluator-api TASK
```

After authoring `evaluator/traces.yaml`, audit every witness against the frozen
golden spec and write cryptographic result records back into the corpus:

```sh
# TODO(curator): confirm audit-traces writes into the merged evaluator/audit.yaml
# `traces:` key before relying on this command as written.
uv run tlacurator audit-traces TASK GOLDEN \
  --output TASK/evaluator/audit.yaml
```

The default is one TLC process at a time. Do not raise `--jobs` on a host where
independent TLC processes contend for local liveness/RMI resources.

Use the analysis tools before you use the scorer. Run each concrete mutated
submission in an isolated development environment. Save its result as
`RESULTS/MUTANT_ID.json`. Then freeze the retained set:

```sh
# TODO(curator): confirm record-mutant-audit writes into the merged evaluator/audit.yaml
# `mutants:` key before relying on this command as written.
uv run tlacurator record-mutant-audit TASK RESULTS \
  --output TASK/evaluator/audit.yaml
uv run tlabench validate-task TASK --private
```

The scorer always requires complete evaluator records. It cannot change the
task package or the dataset metadata. Validation requires all trace digests
and all mutant failure records.

### Release gate

The release gate closes stage 2. It adds no artifact. Each check confirms that
the task is already complete.

Run the golden submission through all gates, then test stutter-only,
accept-everything, omitted-fault, incorrect-threshold, stale-epoch, and
action-splitting mutants as applicable. A failed golden run is a dataset defect,
not a model failure. Correct the defect in stage 2, then run the gate again.
Record the resolution before you retry.

Normalize identifiers, remove names and citations, and compare prompt n-grams
against paper text, artifact documentation, and public TLA+ corpora. A curator
does this comparison by hand. No command does it today. Human review remains
necessary because a low lexical match does not prove semantic decontamination.

Use `curator_status` only to track work and control publication. Use the
dataset properties to select tasks for an experiment.

The gate does not measure whether the prompt alone determines the golden spec.
The source-to-sentence mapping shows that the prompt comes from upstream prose.
Benchmark results show prompt sufficiency after release: if no submission ever
passes a task, examine the prompt before you call the task hard.

## Update the diagram

Update the figure in the same PR as the change. This is necessary when a
change adds, removes, renames, or reroutes a stage, an edge, or a boundary in
the figure. `CONTRIBUTING.md` gives the full test for an architecture-level
change.

Edit `docs/assets/dataset.dot`. Then run:
# Benchmark harness

This document covers the scoring contract, evaluator security, the current
evaluator image pin, and Inspect integration. Read [`ARCHITECTURE.md`](ARCHITECTURE.md) first for the terms
and the two-pipeline overview.

![Benchmark harness run](assets/harness.svg)

The figure shows three blocks side by side. The dataset on the left supplies
one task package per task. Each package has a public part and a private part.
The harness in the middle drives the run and holds the evaluator. The agent
under test is on the right.

The harness opens one run slot per task and run seed. In each slot the harness
gives the agent the public part (1), observes the returned output (2), sends the
frozen output to the evaluator (3), and records the verdict (4). Then it opens
the next slot (5). The harness gives the private part to the evaluator only, and
only after it freezes the candidate.

## Contents

- [1. Scoring contract](#1-scoring-contract)
- [2. Evaluator security](#2-evaluator-security)
- [3. Current evaluator image](#3-current-evaluator-image)
- [4. Inspect integration](#4-inspect-integration)
- [Update the diagram](#update-the-diagram)

## 1. Scoring contract

The headline score is the percentage of tasks passing all mandatory gates.
Absence of a configured mandatory gate fails the task. Hidden evaluator
properties are authoritative; candidate-authored `Safety` and `Liveness`
operators are diagnostic inputs, never a bypass.

The oracle is the authoritative scoring procedure. It uses TLC to check
bidirectional refinement between the candidate and the golden spec. The
golden spec is an input to the oracle. It is not itself an oracle.

### Gates

1. Package/build: safe package and SANY.
2. Execution: small, medium, and edge configurations terminate in budget.
3. Non-vacuity: non-stuttering behavior and required phases/actions are reachable.
4. Positive inclusion: intended hidden witnesses are admitted.
5. Negative exclusion: near misses and source mutants are rejected.
6. Under-specification: the candidate accepts the bounded golden behavior.
7. Over-specification: the golden spec accepts the projected candidate behavior.
8. Safety: hidden invariants hold.
9. Liveness: hidden temporal checks agree across fair and designated unfair cases.
10. Robustness: permutations and allowed finite-scope changes preserve verdicts.

A submission is direct TLA+. The benchmark has no PlusCal submission mode and
no translation step. The package/build gate generates a `CandidateInterface`
module and runs SANY over every required action at its declared arity and every
required operator, so a wrong arity fails the package.

The executable check format maps each check to a gate and an expected TLC
outcome. An expected invariant or temporal violation is useful for hidden
reachability tests; it counts as a successful evaluator check only when the
correct violation marker appears.

Every TLC invocation enforces its own declared timeout. The networkless Docker
wrapper computes a separate aggregate containment deadline from the sum of all
sequential private checks, trace replays, and possible bounded-refinement
stages, with translation and cleanup margin. This outer deadline is not a
second fixed per-task scoring budget and must never be shorter than the
declared inner work.

The task's small configuration and the golden spec must still exhaust
within the declared small-stage limit. Evaluator-generated bidirectional
refinement modules compose the candidate and golden transition systems in one
TLC model, so each such composition receives a derived timeout equal to twice
the declared small-stage limit. This derived allowance does not relax the
candidate's execution gate or the task's two-minute small-scope acceptance
criterion.
The host `--workers` setting is forwarded into the container and applied to
every TLC stage; allocating CPUs to the container without forwarding this
setting would silently leave TLC single-threaded and make declared stage
timeouts depend on the invocation path.

For private scored tasks, the evaluator also loads the audited 20-positive and
20-negative trace corpus automatically. It generates a synchronized monitor
for each action sequence. Positive traces must reach completion while allowing
arbitrary candidate auxiliary state; negative traces must remain unreachable.
These 40 checks are added to the inclusion/exclusion gates and cannot be
disabled by a task's fixed check list.

When `evaluator/golden/Solution.tla` contains only observable state, the evaluator
also checks the candidate's exhaustive-small safety behavior
(`Init /\ [][Next]_vars`) as a temporal refinement of that frozen golden spec. This
rejects extra behavior that happens to preserve the current hidden invariants.
The refinement deliberately excludes each model's fairness conjunct: liveness
and fairness are scored by gate 9, and comparing full `Spec` operators can turn
an extra enabled candidate action into a spurious reverse-refinement failure.
TLC cannot model-check temporal existential hiding,
so when the golden spec declares auxiliary state this forward-refinement subcheck is
explicitly reported as skipped and neutral; projected negative traces plus
task-specific exhaustive hidden checks remain authoritative. If the candidate
declares exactly the required observable variables, the evaluator checks
reverse refinement as well, rejecting omitted golden behavior exhaustively.
Candidates with auxiliary variables retain their right to a different internal
representation. The scorer checks golden behavior inclusion through the
projected positive trace basis rather than by forcing an invalid one-to-one
auxiliary-state mapping.

Curator temporal fixtures conventionally name their state tuple `HiddenVars`.
Before TLC runs a private fixture, the evaluator expands that tuple to every
variable declared by the candidate. This preserves candidate auxiliary state
across fixture stuttering steps; otherwise a correct model with an extra
history variable can fail because the private temporal specification leaves
that variable unspecified. Fixture initial predicates must still begin from
candidate `Init` (or otherwise initialize the full candidate state).

### Repeated runs

examples/submissions/chang-roberts-election/direct/Solution.cfg
examples/submissions/chang-roberts-election/direct/Solution.tla
examples/submissions/chang-roberts-election/direct/submission.json
examples/submissions/priority-message-resource-pool/direct/Solution.cfg
examples/submissions/priority-message-resource-pool/direct/Solution.tla
examples/submissions/priority-message-resource-pool/direct/submission.json
examples/submissions/readers-writers-fifo/golden/Solution.cfg
examples/submissions/readers-writers-fifo/golden/Solution.tla
examples/submissions/readers-writers-fifo/golden/submission.json
examples/submissions/ring-credit-termination/golden/Solution.cfg
examples/submissions/ring-credit-termination/golden/Solution.tla
examples/submissions/ring-credit-termination/golden/submission.json
examples/submissions/sequence-ring-multicast/golden/Solution.cfg
examples/submissions/sequence-ring-multicast/golden/Solution.tla
examples/submissions/sequence-ring-multicast/golden/submission.json
examples/submissions/transaction-commit/direct/Solution.cfg
examples/submissions/transaction-commit/direct/Solution.tla
examples/submissions/transaction-commit/direct/submission.json
chang-roberts-election   semantic_validation: unknown   evaluator_validation: satisfied 
priority-message-resource-pool   semantic_validation: unknown   evaluator_validation: satisfied 
readers-writers-fifo   semantic_validation: unknown   evaluator_validation: satisfied 
ring-credit-termination   semantic_validation: unknown   evaluator_validation: satisfied 
sequence-ring-multicast   semantic_validation: unknown   evaluator_validation: satisfied 
transaction-commit   semantic_validation: unknown   evaluator_validation: satisfied 

exec
/bin/zsh -lc "sed -n '130,305p' src/tla_agent_bench/cli.py; sed -n '390,425p' tests/test_task_batch.py; rg -n \"token_limit\" src/tla_agent_bench/task_batch.py src/tla_agent_bench -g '*.py' | head -80" in /Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo
 succeeded in 0ms:
    semantic_task.add_argument("--output", type=Path)

    run_task_cli_agent = sub.add_parser("run-task-agent")
    run_task_cli_agent.add_argument("manifest", type=Path)
    run_task_cli_agent.add_argument(
        "--root",
        type=Path,
        help="package root containing the prompt (defaults to manifest directory)",
    )
    _add_agent_selection(run_task_cli_agent)
    run_task_cli_agent.add_argument("--run-seed", type=int, default=1)
    run_task_cli_agent.add_argument(
        "--results",
        type=Path,
        default=Path("results/task-agents"),
    )
    run_task_cli_agent.add_argument(
        "--wall-time-seconds",
        type=int,
        default=OFFICIAL_WALL_TIME_SECONDS,
    )
    run_task_cli_agent.add_argument(
        "--token-limit",
        type=int,
        default=OFFICIAL_TOKEN_LIMIT,
    )
    run_task_cli_agent.add_argument(
        "--tool-call-limit",
        type=int,
        default=OFFICIAL_TOOL_CALL_LIMIT,
    )
    run_task_cli_agent.add_argument("--jar", type=Path)
    run_task_cli_agent.add_argument(
        "--evaluator-image",
        default="tla-agent-bench:local",
    )
    run_task_cli_agent.add_argument(
        "--diagnostic-timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )

    run_task_batch = sub.add_parser("run-task-batch")
    run_task_batch.add_argument(
        "--metadata",
        type=Path,
        default=REPOSITORY / DEFAULT_DATASET_METADATA,
        help="dataset metadata",
    )
    run_task_batch.add_argument(
        "--require",
        action="append",
        default=[],
        metavar="PROPERTY=STATE",
        help="repeat this option to require dataset property states",
    )
    _add_agent_selection(run_task_batch)
    run_task_batch.add_argument(
        "--seeds",
        default="1",
        help="comma-separated positive run seeds",
    )
    run_task_batch.add_argument("--limit", type=int)
    run_task_batch.add_argument(
        "--shard-count",
        type=int,
        default=1,
        help="split the filtered task list into this many deterministic shards",
    )
    run_task_batch.add_argument(
        "--shard-index",
        type=int,
        default=0,
        help="zero-based deterministic shard to run",
    )
    run_task_batch.add_argument(
        "--task-id",
        action="append",
        default=[],
        help=(
            "select one task from the filtered set; repeat as needed; "
            "--semantic requires contract/config sidecars"
        ),
    )
    run_task_batch.add_argument(
        "--results",
        type=Path,
        default=Path("results/task-agents"),
    )
    run_task_batch.add_argument("--dry-run", action="store_true")
    evaluator_group = run_task_batch.add_mutually_exclusive_group()
    evaluator_group.add_argument(
        "--evaluator",
        choices=[item.value for item in EvaluatorName],
        default=EvaluatorName.SIMPLE.value,
        help="post-generation evaluator profile (default: simple)",
    )
    evaluator_group.add_argument(
        "--semantic",
        action="store_true",
        help=(
            "backward-compatible alias for --evaluator semantic"
        ),
    )
    run_task_batch.add_argument(
        "--wall-time-seconds",
        type=int,
        default=OFFICIAL_WALL_TIME_SECONDS,
    )
    run_task_batch.add_argument(
        "--token-limit",
        type=int,
        default=OFFICIAL_TOKEN_LIMIT,
    )
    run_task_batch.add_argument(
        "--tool-call-limit",
        type=int,
        default=OFFICIAL_TOOL_CALL_LIMIT,
    )
    run_task_batch.add_argument("--jar", type=Path)
    run_task_batch.add_argument(
        "--evaluator-image",
        default="tla-agent-bench:local",
    )
    run_task_batch.add_argument(
        "--diagnostic-timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )
    run_task_batch.add_argument(
        "--semantic-image",
        default="tla-agent-bench:semantic-current",
    )
    run_task_batch.add_argument(
        "--semantic-timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )
    run_task_batch.add_argument("--output", type=Path)

    summarize = sub.add_parser("summarize")
    summarize.add_argument("results", type=Path)
    summarize.add_argument("--bootstrap-replicates", type=int, default=10_000)
    summarize.add_argument("--output", type=Path)

    run_cli_agent = sub.add_parser("run-agent")
    run_cli_agent.add_argument("task", type=Path)
    _add_agent_selection(run_cli_agent)
    run_cli_agent.add_argument("--run-seed", type=int, default=1)
    run_cli_agent.add_argument("--results", type=Path, default=Path("results/baselines"))
    run_cli_agent.add_argument(
        "--wall-time-seconds", type=int, default=OFFICIAL_WALL_TIME_SECONDS
    )
    run_cli_agent.add_argument(
        "--token-limit", type=int, default=OFFICIAL_TOKEN_LIMIT
    )
    run_cli_agent.add_argument(
        "--tool-call-limit", type=int, default=OFFICIAL_TOOL_CALL_LIMIT
    )
    run_cli_agent.add_argument("--jar", type=Path)
    run_cli_agent.add_argument("--evaluator-image", default="tla-agent-bench:local")
    run_cli_agent.add_argument("--no-score", action="store_true")

    summarize_agents = sub.add_parser("summarize-agent-runs")
    summarize_agents.add_argument("results", type=Path)

    score_simple = sub.add_parser("score-simple-milestone")
    score_simple.add_argument("results", type=Path)
    score_simple.add_argument(
        "--batch",
        action="append",
        type=Path,
        default=[],
        help="authoritative task batch execution; repeat for multiple batches",
    )
    score_simple.add_argument("--threshold", type=float, default=0.4)
            "--seeds",
            "1,2",
            "--limit",
            "3",
            "--task-id",
            "aiorwlock-current-production",
            "--require",
            "source_record=satisfied",
            "--dry-run",
            "--semantic",
        ]
    )
    assert args.command == "run-task-batch"
    assert args.metadata == REPOSITORY / "dataset/metadata.yaml"
    assert args.require == ["source_record=satisfied"]
    assert args.dry_run is True
    assert args.semantic is True
    assert args.evaluator == "simple"
    assert args.shard_count == 1
    assert args.shard_index == 0
    assert args.wall_time_seconds == 5_400
    assert args.token_limit == 20_000_000
    assert args.tool_call_limit == 300

    named = _parser().parse_args(
        [
            "run-task-batch",
            "--agent",
            "codex",
            "--evaluator",
            "semantic",
            "--shard-count",
            "4",
            "--shard-index",
            "2",
        ]
src/tla_agent_bench/task_agents.py:114:Budgets: {limits.wall_time_seconds} seconds, {limits.token_limit} total tokens,
src/tla_agent_bench/inspect_adapter.py:160:        token_limit=OFFICIAL_TOKEN_LIMIT,
src/tla_agent_bench/baselines.py:17:            "token_limit",
src/tla_agent_bench/executor/base.py:40:    {"wall_time_limit", "token_limit", "tool_call_limit"}
src/tla_agent_bench/executor/base.py:46:    token_limit: int = Field(default=OFFICIAL_TOKEN_LIMIT, ge=1)
src/tla_agent_bench/cli.py:397:                    token_limit=args.token_limit,
src/tla_agent_bench/cli.py:413:                token_limit=args.token_limit,
src/tla_agent_bench/cli.py:471:                    token_limit=args.token_limit,
src/tla_agent_bench/simple_milestone.py:27:    "token_limit",
src/tla_agent_bench/executor/supervisor.py:141:            if running and tracker.tokens > limits.token_limit:
src/tla_agent_bench/executor/supervisor.py:142:                termination_reason = "token_limit"
src/tla_agent_bench/executor/supervisor.py:173:        and tracker.tokens <= limits.token_limit

codex
I recommend a fourth option: **A-plus**. Publish the artifact-first method and six-task pilot now, but first complete two validation gates:

1. Produce bidirectional identity records for all six tasks.
2. Run all six independent expert submissions through the complete evaluator.

Do not expand to 15 or 30 before this paper. Those additions would delay the paper and introduce less-audited artifacts precisely when the central contribution is evaluator validity.

1. **Do not use Option B for headline tasks.** LLM involvement is not automatically circular, but semantic authority must remain human and source-grounded.

Acceptable assistance includes deterministic wrapper generation, trace projection, mutant proposals, configuration templates, record generation, and drafting checks that experts subsequently verify.

The line is crossed when an evaluated model family decides any expected behavior: which upstream invariant becomes a gate, how it maps to the observable interface, which finite bounds are representative, whether a mutant is genuinely wrong, or what verdict a trace deserves. Upstream golden systems reduce circularity but do not remove it because checks, projections, and configurations determine what equivalence the benchmark actually measures.

A reviewer could reasonably reject B if “human review” means approving model-generated packages without the documented Expert A/B/C process. Model-generated proposals with independent semantic review, provenance, expert-solution calibration, and mutant audits are defensible, but they do not plausibly reduce 24 expert-days to 2–4 days.

2. **Thirty mixed tasks containing 20 non-canonical tasks are statistically stronger than 15 non-canonical tasks—if results are stratified.** At the worst-case pass probability, the approximate 95% sampling margins are ±25 percentage points for 15 tasks, ±22 for 20, and ±18 for 30. Run seeds do not fix this because the task, not the seed, is the main independent unit.

For contamination, 15 clean tasks are stronger than a blended 30-task headline. But 20 clean tasks are stronger than 15 clean tasks. Therefore, the eventual 30-task study should report the 20 non-canonical tasks as the primary estimate and the canonical tasks as a separate development-anchor stratum. Never let the mixed aggregate conceal the clean result.

3. **A confirmed false rejection is a task/evaluator defect, not automatically a fatal paper result.** It becomes fatal to benchmark results if you leave the defect in place and count agent failures from that evaluator.

For the present six-task release, require **0 confirmed false rejects out of 6**. If one fails:

- First determine whether the submission violates the frozen prompt or interface.
- If it is genuinely valid, repair or remove that task.
- Rerun the full release gate and disclose the calibration failure and resolution.

That is a publishable and useful calibration finding in an evaluator-method paper. However, six submissions cannot estimate a general false-reject rate: even 0/6 leaves a one-sided 95% upper bound of about 39%. Predeclare a long-term target below 5%; approximately 59 independent valid submissions with zero failures are needed to put the corresponding upper bound below 5%.

4. **`semantic_validation: unknown` materially undermines the preservation claim.** You currently have source-grounded golden specs, not recorded proof that they preserve the pinned upstream transition systems. Evaluator completeness and mutant discrimination do not establish that identity.

Identity records are not a blocker for engineering runs, container tests, or budget calibration. They are a blocker for official agent scoring and for the unqualified claim that the golden specs preserve upstream semantics. Complete these records before spending the official evaluation budget. A failed identity check is a dataset defect and may require changing the golden spec, which would invalidate evaluator artifacts derived from it.

5. **Treat 250,000 tokens as a plausible pilot limit, not yet an empirically validated limit.** It is large enough that I would not predict inevitable truncation, but task complexity and repeated TLC repair loops make intuition unreliable.

On development anchors, record:

- total tokens and tokens per invocation;
- tokens to first parse, first TLC run, and first semantically plausible model;
- number and outcomes of TLC feedback cycles;
- wall time and tool calls;
- cumulative-token success curves;
- cap hits and near-cap failures;
- post-hoc overshoot for executors that cannot enforce the limit live.

I would accept the budget if fewer than 5–10% of development runs hit it, successful runs mostly finish well below it, and success has largely plateaued before 250,000. If failures remain concentrated near the cap or success is still rising sharply there, the experiment is measuring censoring. Freeze the final limit after this declared development calibration and before headline runs.

One audit detail remains: [tests/test_task_batch.py](</Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/tests/test_task_batch.py:411>) still expects `20_000_000`, although the CLI now uses `OFFICIAL_TOKEN_LIMIT`. That stale assertion should be reconciled before relying on the suite.
tokens used
54,106
I recommend a fourth option: **A-plus**. Publish the artifact-first method and six-task pilot now, but first complete two validation gates:

1. Produce bidirectional identity records for all six tasks.
2. Run all six independent expert submissions through the complete evaluator.

Do not expand to 15 or 30 before this paper. Those additions would delay the paper and introduce less-audited artifacts precisely when the central contribution is evaluator validity.

1. **Do not use Option B for headline tasks.** LLM involvement is not automatically circular, but semantic authority must remain human and source-grounded.

Acceptable assistance includes deterministic wrapper generation, trace projection, mutant proposals, configuration templates, record generation, and drafting checks that experts subsequently verify.

The line is crossed when an evaluated model family decides any expected behavior: which upstream invariant becomes a gate, how it maps to the observable interface, which finite bounds are representative, whether a mutant is genuinely wrong, or what verdict a trace deserves. Upstream golden systems reduce circularity but do not remove it because checks, projections, and configurations determine what equivalence the benchmark actually measures.

A reviewer could reasonably reject B if “human review” means approving model-generated packages without the documented Expert A/B/C process. Model-generated proposals with independent semantic review, provenance, expert-solution calibration, and mutant audits are defensible, but they do not plausibly reduce 24 expert-days to 2–4 days.

2. **Thirty mixed tasks containing 20 non-canonical tasks are statistically stronger than 15 non-canonical tasks—if results are stratified.** At the worst-case pass probability, the approximate 95% sampling margins are ±25 percentage points for 15 tasks, ±22 for 20, and ±18 for 30. Run seeds do not fix this because the task, not the seed, is the main independent unit.

For contamination, 15 clean tasks are stronger than a blended 30-task headline. But 20 clean tasks are stronger than 15 clean tasks. Therefore, the eventual 30-task study should report the 20 non-canonical tasks as the primary estimate and the canonical tasks as a separate development-anchor stratum. Never let the mixed aggregate conceal the clean result.

3. **A confirmed false rejection is a task/evaluator defect, not automatically a fatal paper result.** It becomes fatal to benchmark results if you leave the defect in place and count agent failures from that evaluator.

For the present six-task release, require **0 confirmed false rejects out of 6**. If one fails:

- First determine whether the submission violates the frozen prompt or interface.
- If it is genuinely valid, repair or remove that task.
- Rerun the full release gate and disclose the calibration failure and resolution.

That is a publishable and useful calibration finding in an evaluator-method paper. However, six submissions cannot estimate a general false-reject rate: even 0/6 leaves a one-sided 95% upper bound of about 39%. Predeclare a long-term target below 5%; approximately 59 independent valid submissions with zero failures are needed to put the corresponding upper bound below 5%.

4. **`semantic_validation: unknown` materially undermines the preservation claim.** You currently have source-grounded golden specs, not recorded proof that they preserve the pinned upstream transition systems. Evaluator completeness and mutant discrimination do not establish that identity.

Identity records are not a blocker for engineering runs, container tests, or budget calibration. They are a blocker for official agent scoring and for the unqualified claim that the golden specs preserve upstream semantics. Complete these records before spending the official evaluation budget. A failed identity check is a dataset defect and may require changing the golden spec, which would invalidate evaluator artifacts derived from it.

5. **Treat 250,000 tokens as a plausible pilot limit, not yet an empirically validated limit.** It is large enough that I would not predict inevitable truncation, but task complexity and repeated TLC repair loops make intuition unreliable.

On development anchors, record:

- total tokens and tokens per invocation;
- tokens to first parse, first TLC run, and first semantically plausible model;
- number and outcomes of TLC feedback cycles;
- wall time and tool calls;
- cumulative-token success curves;
- cap hits and near-cap failures;
- post-hoc overshoot for executors that cannot enforce the limit live.

I would accept the budget if fewer than 5–10% of development runs hit it, successful runs mostly finish well below it, and success has largely plateaued before 250,000. If failures remain concentrated near the cap or success is still rising sharply there, the experiment is measuring censoring. Freeze the final limit after this declared development calibration and before headline runs.

One audit detail remains: [tests/test_task_batch.py](</Users/runchaohan/conductor/workspaces/fv-agent-bench/cairo/tests/test_task_batch.py:411>) still expects `20_000_000`, although the CLI now uses `OFFICIAL_TOKEN_LIMIT`. That stale assertion should be reconciled before relying on the suite.
