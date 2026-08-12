---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* Model of the historical Python asyncio lock after the canceled-waiter   *)
(* fix.  Cancellation is restricted to waiting tasks and a canceled task   *)
(* keeps its entry in the waiter sequence, but a waiter sequence whose     *)
(* entries are all canceled no longer prevents a running task from         *)
(* acquiring an otherwise available lock.                                  *)
(*                                                                         *)
(*   V1 : the lock, either `locked' or `unlocked'                          *)
(*   V2 : the state of every task                                          *)
(*   V3 : the ordered sequence of waiters, possibly holding stale          *)
(*        (canceled) entries                                               *)
(***************************************************************************)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Tasks,                        \* the set of tasks
          running, acquired, waiting,   \* task states
          wakeup, canceled, done,
          locked, unlocked              \* lock states

VARIABLES V3,                           \* waiter sequence
          V1,                           \* lock state
          V2                            \* task states

vars == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

-----------------------------------------------------------------------------
(***************************************************************************)
(* Helpers.                                                                *)
(***************************************************************************)

Indices(s) == 1 .. Len(s)

\* The sequence s with the entry at position i removed.
Drop(s, i) == SubSeq(s, 1, i - 1) \o SubSeq(s, i + 1, Len(s))

\* Positions of waiters that have not been canceled.
LiveIndices == {i \in Indices(V3) : V2[V3[i]] # canceled}

\* Every entry of the waiter sequence names a canceled task.  This is the
\* repaired guard: the empty sequence satisfies it vacuously, and so does a
\* sequence all of whose entries are stale.
AllWaitersCanceled == \A i \in Indices(V3) : V2[V3[i]] = canceled

\* No task has been marked for wakeup by a release that has not completed.
NoWakeupPending == \A t \in Tasks : V2[t] # wakeup

\* The lock may be taken directly by a running task.
LockAvailable == /\ NoWakeupPending
                 /\ V1 = unlocked
                 /\ AllWaitersCanceled

-----------------------------------------------------------------------------
(***************************************************************************)
(* Initial state: every task is running, the lock is free, nobody waits.   *)
(***************************************************************************)
Init == /\ V2 = [t \in Tasks |-> running]
        /\ V1 = unlocked
        /\ V3 = <<>>

-----------------------------------------------------------------------------
(***************************************************************************)
(* Actions.                                                                *)
(***************************************************************************)

(* The fixed acquisition.  A running task takes the lock at once when it is *)
(* available; otherwise it becomes a waiter and is appended to V3.          *)
Acquire(task) ==
    /\ V2[task] = running
    /\ IF LockAvailable
         THEN /\ V1' = locked
              /\ V2' = [V2 EXCEPT ![task] = acquired]
              /\ UNCHANGED V3
         ELSE /\ V2' = [V2 EXCEPT ![task] = waiting]
              /\ V3' = Append(V3, task)
              /\ UNCHANGED V1

(* Release by the holder: the lock is freed, the holder finishes, and the   *)
(* first noncanceled waiter -- if any -- is marked for wakeup.  The waiter  *)
(* sequence is not modified, so canceled entries stay in place.             *)
Release(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ IF LiveIndices # {}
         THEN LET first == CHOOSE i \in LiveIndices :
                              \A j \in LiveIndices : i =< j
              IN  V2' = [V2 EXCEPT ![task] = done, ![V3[first]] = wakeup]
         ELSE V2' = [V2 EXCEPT ![task] = done]
    /\ UNCHANGED V3

(* The woken task completes its acquisition: it takes the lock and drops    *)
(* its own entry from the waiter sequence.                                  *)
Wakeup(task) ==
    /\ V2[task] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = LET here == CHOOSE i \in Indices(V3) : V3[i] = task
             IN  Drop(V3, here)

(* Cancellation, restricted to waiting tasks; the stale waiter entry stays. *)
Cancel(task) ==
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

(* Termination stutter, enabled once no task can make progress any more.    *)
AllFinished == \A t \in Tasks : V2[t] \in {done, canceled}

Terminating == /\ AllFinished
               /\ UNCHANGED vars

-----------------------------------------------------------------------------
Next == \E task \in Tasks :
            \/ Acquire(task)
            \/ Cancel(task)
            \/ Release(task)
            \/ Wakeup(task)
            \/ Terminating

Fairness == \A task \in Tasks :
                /\ WF_vars(Acquire(task))
                /\ WF_vars(Release(task))
                /\ WF_vars(Wakeup(task))

Spec == Init /\ [][Next]_vars /\ Fairness

-----------------------------------------------------------------------------
(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)

TypeOK == /\ V2 \in [Tasks -> TaskStates]
          /\ V1 \in LockStates
          /\ DOMAIN V3 = Indices(V3)
          /\ \A i \in Indices(V3) : V3[i] \in Tasks

MutualExclusion == Cardinality({t \in Tasks : V2[t] = acquired}) =< 1

LockProgress == (V1 = locked) ~> (V1 = unlocked)

Termination == <>(\A t \in Tasks : V2[t] \in {done, canceled})
=============================================================================
