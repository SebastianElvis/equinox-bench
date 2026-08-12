---------------------------- MODULE Solution ----------------------------
(* Historical Python asyncio Lock after the canceled-waiter fix.           *)
(* Cancellation stays restricted to waiting tasks and canceled entries     *)
(* remain in the waiter sequence, but a waiter sequence whose entire range *)
(* is canceled no longer blocks immediate acquisition.                    *)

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
(* Type correctness *)

TypeOK ==
    /\ V1 \in LockStates
    /\ V2 \in [Tasks -> TaskStates]
    /\ V3 \in Seq(Tasks)

----------------------------------------------------------------------------
(* Initial states *)

Init ==
    /\ V1 = unlocked
    /\ V2 = [t \in Tasks |-> running]
    /\ V3 = <<>>

----------------------------------------------------------------------------
(* Every task named by V3 is canceled: the repaired admissibility guard.   *)
(* Vacuously true when V3 is empty, so the historical empty-queue case is  *)
(* a special case of this condition.                                      *)

AllWaitersCanceled == \A i \in 1..Len(V3) : V2[V3[i]] = canceled

NoTaskAwaitingWakeup == \A s \in Tasks : V2[s] # wakeup

(* A running task attempts acquisition: it succeeds immediately when the   *)
(* lock is free, nobody is currently being woken, and every waiter on the  *)
(* queue is stale (canceled); otherwise it joins the waiter queue.         *)
Acquire(t) ==
    /\ V2[t] = running
    /\ IF /\ V1 = unlocked
          /\ NoTaskAwaitingWakeup
          /\ AllWaitersCanceled
       THEN /\ V2' = [V2 EXCEPT ![t] = acquired]
            /\ V1' = locked
            /\ UNCHANGED V3
       ELSE /\ V2' = [V2 EXCEPT ![t] = waiting]
            /\ V3' = Append(V3, t)
            /\ UNCHANGED V1

(* Only a waiting task may be canceled; its waiter-sequence entry survives *)
(* as a stale record.                                                     *)
Cancel(t) ==
    /\ V2[t] = waiting
    /\ V2' = [V2 EXCEPT ![t] = canceled]
    /\ UNCHANGED <<V1, V3>>

(* Release unlocks and completes the holder, then marks the first          *)
(* noncanceled (still-waiting) task in queue order for wakeup, without     *)
(* altering the sequence itself.                                          *)
Release(t) ==
    /\ V2[t] = acquired
    /\ V1' = unlocked
    /\ LET WaitingIdx == {i \in 1..Len(V3) : V2[V3[i]] = waiting}
       IN IF WaitingIdx = {}
          THEN V2' = [V2 EXCEPT ![t] = done]
          ELSE LET i0 == CHOOSE i \in WaitingIdx : \A j \in WaitingIdx : i <= j
               IN V2' = [V2 EXCEPT ![t] = done, ![V3[i0]] = wakeup]
    /\ UNCHANGED V3

(* A woken task acquires the lock and removes its (unique) waiter entry.  *)
Wakeup(t) ==
    /\ V2[t] = wakeup
    /\ V2' = [V2 EXCEPT ![t] = acquired]
    /\ V1' = locked
    /\ V3' = SelectSeq(V3, LAMBDA x : x # t)

(* Stutter step enabled once every task has reached a terminal status; it  *)
(* keeps the specification free of deadlock states once the system quiesces. *)
Terminated ==
    /\ \A t \in Tasks : V2[t] \in {done, canceled}
    /\ UNCHANGED vars

----------------------------------------------------------------------------

Next ==
    \/ \E t \in Tasks : Acquire(t) \/ Cancel(t) \/ Release(t) \/ Wakeup(t)
    \/ Terminated

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A t \in Tasks : WF_vars(Acquire(t))
    /\ \A t \in Tasks : WF_vars(Release(t))
    /\ \A t \in Tasks : WF_vars(Wakeup(t))

----------------------------------------------------------------------------
(* Properties for model checking *)

MutualExclusion == Cardinality({t \in Tasks : V2[t] = acquired}) <= 1

LockProgress == [](V1 = locked => <>(V1 = unlocked))

Termination == \A t \in Tasks : <>(V2[t] \in {done, canceled})

=============================================================================
