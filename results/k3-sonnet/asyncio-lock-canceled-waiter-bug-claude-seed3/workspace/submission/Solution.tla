---------------------------- MODULE Solution ----------------------------
(* Historical asyncio-style lock: cancellation only reaches waiting tasks,   *)
(* and a canceled waiter's entry is never removed from the waiter sequence, *)
(* reproducing the documented stale-waiter deadlock.                        *)

EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS
    Tasks,
    running, acquired, waiting, wakeup, canceled, done,
    locked, unlocked

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

----------------------------------------------------------------------------
(* Helpers *)

\* Index of task's (unique) occurrence in seq
IndexOf(seq, task) == CHOOSE i \in 1..Len(seq) : seq[i] = task

\* Sequence with task's occurrence deleted
Remove(seq, task) ==
    LET i == IndexOf(seq, task)
    IN SubSeq(seq, 1, i - 1) \o SubSeq(seq, i + 1, Len(seq))

\* No task currently marked to receive the lock
NoWakeupPending == \A t \in Tasks : V2[t] # wakeup

\* Indices in seq that still hold a genuinely waiting (not canceled) task
WaitingIndices(seq) == {i \in 1..Len(seq) : V2[seq[i]] = waiting}

\* Smallest index among a nonempty index set
MinIndex(S) == CHOOSE i \in S : \A j \in S : i <= j

----------------------------------------------------------------------------
(* Initial state *)

Init ==
    /\ V1 = unlocked
    /\ V2 = [t \in Tasks |-> running]
    /\ V3 = <<>>

----------------------------------------------------------------------------
(* Actions *)

\* A running task attempts to acquire; it only succeeds immediately when no
\* one is queued for wakeup, the waiter sequence is empty, and the lock is
\* free. Otherwise it becomes waiting and is appended to the sequence, even
\* if the sequence contains only stale canceled entries.
Acquire(task) ==
    /\ V2[task] = running
    /\ IF /\ NoWakeupPending
          /\ V3 = <<>>
          /\ V1 = unlocked
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ V3' = V3
       ELSE /\ V1' = V1
            /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ V3' = Append(V3, task)

\* Only a waiting task may be canceled; its sequence entry is retained.
Cancel(task) ==
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V1, V3>>

\* The holder releases the lock, completing itself and, when a genuinely
\* waiting entry exists in the sequence, marking the earliest one for
\* wakeup. Sequence entries (including canceled ones) are never removed.
Release(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ V3' = V3
    /\ LET idxs == WaitingIndices(V3)
       IN IF idxs = {}
          THEN V2' = [V2 EXCEPT ![task] = done]
          ELSE LET w == V3[MinIndex(idxs)]
               IN V2' = [V2 EXCEPT ![task] = done, ![w] = wakeup]

\* A woken task completes its acquisition and removes its own entry.
WakeupAcquire(task) ==
    /\ V2[task] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = Remove(V3, task)

\* Once every task is done or canceled the system stutters forever.
TerminationStutter ==
    /\ \A t \in Tasks : V2[t] \in {done, canceled}
    /\ UNCHANGED vars

A1(task) == Cancel(task) \/ Acquire(task) \/ Release(task) \/ WakeupAcquire(task)

Next == (\E task \in Tasks : A1(task)) \/ TerminationStutter

----------------------------------------------------------------------------
(* Fairness: acquisition, release, and wakeup are weakly fair per task.     *)
(* Cancellation is deliberately left unfair.                                *)

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A t \in Tasks :
        /\ WF_vars(Acquire(t))
        /\ WF_vars(Release(t))
        /\ WF_vars(WakeupAcquire(t))

----------------------------------------------------------------------------
(* Properties *)

TypeOK ==
    /\ V1 \in LockStates
    /\ V2 \in [Tasks -> TaskStates]
    /\ V3 \in Seq(Tasks)

MutualExclusion == Cardinality({t \in Tasks : V2[t] = acquired}) <= 1

Termination == <>(\A t \in Tasks : V2[t] \in {done, canceled})

LockProgress == [](V1 = locked => <>(V1 = unlocked))

O1 == TypeOK
O2 == MutualExclusion
O3 == Termination
O4 == LockProgress

============================================================================
