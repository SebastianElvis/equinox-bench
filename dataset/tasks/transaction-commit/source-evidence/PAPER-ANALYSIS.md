# Gray–Lamport transaction commit: benchmark extraction

## Problem and abstract contract

Resource managers must decide commit or abort consistently. The abstract
model starts every RM in `working`; an RM may prepare, may commit only after
all RMs have prepared, and may abort only while no RM has committed. This is
the role of the pinned `TCommit.tla`.

## Selected operational algorithm

The task selects the pinned `TwoPhase.tla`, not the abstract contract and not
Paxos Commit. Each RM can prepare and send a persistent Prepared message.
The manager separately records processing that message. It commits only after
processing all participants, or aborts spontaneously before deciding. A
decision broadcast enables independent RM receive actions.

The distinction between `msgs` and `tmPrepared` is essential. It separates
message sending from manager receipt while avoiding an explicit delivery
queue. Because `msgs` is a set, repeated sends and receives are idempotent.

## Properties and non-claims

The safety objective is decision consistency, supported by invariants about
Prepared provenance and uniqueness of the manager decision. The artifact
asserts refinement to abstract transaction commit.

The paper discusses conditional non-triviality and non-blocking requirements
informally, but explicitly says the appendix omits progress and real-time
assumptions. Therefore this task has no fairness or termination obligation.
It also has no crash, recovery, stable-storage, or leader-replacement state.

## Benchmark discriminators

The hidden evidence distinguishes:

- all Prepared messages sent versus all processed by the manager;
- a local spontaneous abort versus an Abort broadcast;
- manager decision stability;
- send-before-receive causality;
- local-state guards on prepare and spontaneous abort;
- per-participant message identity and action parameter types.
