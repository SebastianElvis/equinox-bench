---------------------------- MODULE Solution ----------------------------
(* Historical Python asyncio lock, with cancellation modeled as a fault  *)
(* that may strike a task in any state, including while holding the     *)
(* lock (which can therefore deadlock the lock forever).                *)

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
(* Initial state: every task running, lock unlocked, no waiters. *)

Init ==
    /\ V1 = unlocked
    /\ V2 = [t \in Tasks |-> running]
    /\ V3 = <<>>

----------------------------------------------------------------------------
(* A1: attempt to acquire.  Immediate acquisition is possible only when   *)
(* no task is already marked for wakeup, the waiter sequence is empty,    *)
(* and the lock is unlocked; otherwise the task waits by queueing itself. *)

A1(task) ==
    /\ V2[task] = running
    /\ IF /\ V3 = <<>>
          /\ V1 = unlocked
          /\ \A t \in Tasks : V2[t] # wakeup
       THEN /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ V1' = locked
            /\ V3' = V3
       ELSE /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ V3' = Append(V3, task)
            /\ V1' = V1

(* A4: release an acquired lock.  Unlocks and marks the holder done.     *)
(* Conceptually filters the waiter sequence for the first non-canceled   *)
(* waiter and marks it for wakeup; the sequence itself is left unchanged. *)

A4(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ LET NonCanceled == {i \in DOMAIN V3 : V2[V3[i]] # canceled}
       IN IF NonCanceled = {}
          THEN V2' = [V2 EXCEPT ![task] = done]
          ELSE LET idx == CHOOSE i \in NonCanceled : \A j \in NonCanceled : i <= j
                   waiter == V3[idx]
               IN V2' = [V2 EXCEPT ![task] = done, ![waiter] = wakeup]
    /\ V3' = V3

(* A5: complete a wakeup.  The woken task locks the lock, becomes         *)
(* acquired, and removes itself from the waiter sequence.                 *)

A5(task) ==
    /\ V2[task] = wakeup
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V1' = locked
    /\ V3' = SelectSeq(V3, LAMBDA t : t # task)

(* A2: cancellation, the modeled fault.  No precondition; strikes a task  *)
(* in any state and only changes that task to canceled.                   *)

A2(task) ==
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ V1' = V1
    /\ V3' = V3

(* A3: designated termination stutter, enabled once every task is done    *)
(* or canceled. *)

A3 ==
    /\ \A t \in Tasks : V2[t] \in {done, canceled}
    /\ UNCHANGED vars

----------------------------------------------------------------------------

Next ==
    \/ \E task \in Tasks : A1(task) \/ A4(task) \/ A5(task) \/ A2(task)
    \/ A3

----------------------------------------------------------------------------
(* O1: type correctness restricts task and lock states. *)

O1 ==
    /\ V1 \in LockStates
    /\ V2 \in [Tasks -> TaskStates]
    /\ V3 \in Seq(Tasks)

(* O2: mutual exclusion -- no two distinct tasks are acquired simultaneously. *)

O2 ==
    \A t1, t2 \in Tasks : (V2[t1] = acquired /\ V2[t2] = acquired) => t1 = t2

(* O3: termination -- every task eventually completes or is canceled. *)

O3 == <>(\A t \in Tasks : V2[t] \in {done, canceled})

(* O4: unlock-progress -- every time the lock becomes locked it eventually *)
(* becomes unlocked again.  Intentionally not required by this variant     *)
(* because canceling the holder deadlocks the lock forever.                *)

O4 == (V1 = locked) ~> (V1 = unlocked)

(* O5: fairness -- acquisition, release, and wakeup are weakly fair for    *)
(* every task; cancellation is not fair. *)

O5 ==
    /\ \A t \in Tasks : WF_vars(A1(t))
    /\ \A t \in Tasks : WF_vars(A4(t))
    /\ \A t \in Tasks : WF_vars(A5(t))

----------------------------------------------------------------------------

Spec == Init /\ [][Next]_vars /\ O5

============================================================================
