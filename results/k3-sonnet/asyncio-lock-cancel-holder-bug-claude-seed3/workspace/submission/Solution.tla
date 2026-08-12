---------------------------- MODULE Solution ----------------------------
(* Historical Python asyncio Lock, modeled with a fault: cancellation may   *)
(* strike a task in any state, including while it holds the lock.  That    *)
(* particular fault can produce a genuine deadlock, which is an intended,  *)
(* documented behavior of this buggy variant.                              *)

EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

----------------------------------------------------------------------------
Init ==
  /\ V1 = unlocked
  /\ V2 = [t \in Tasks |-> running]
  /\ V3 = <<>>

(* A1: a running task attempts to acquire the lock.  It acquires           *)
(* immediately only when no task is already marked for wakeup, the        *)
(* waiter sequence is empty, and the lock is unlocked; otherwise it        *)
(* becomes waiting and is appended to the waiter sequence.                 *)
A1(task) ==
  /\ V2[task] = running
  /\ IF /\ ~ (\E t \in Tasks : V2[t] = wakeup)
        /\ V3 = <<>>
        /\ V1 = unlocked
     THEN /\ V1' = locked
          /\ V2' = [V2 EXCEPT ![task] = acquired]
          /\ V3' = V3
     ELSE /\ V1' = V1
          /\ V2' = [V2 EXCEPT ![task] = waiting]
          /\ V3' = Append(V3, task)

(* A4: releases an acquired lock.  Unlocks the lock, marks the holder      *)
(* done, and -- if some waiter in the (unchanged) sequence is not          *)
(* canceled -- marks the first such waiter for wakeup.                     *)
A4(task) ==
  /\ V2[task] = acquired
  /\ V1' = unlocked
  /\ V3' = V3
  /\ LET Indices == {i \in 1..Len(V3) : V2[V3[i]] # canceled}
     IN IF Indices = {}
        THEN V2' = [V2 EXCEPT ![task] = done]
        ELSE LET idx == CHOOSE i \in Indices : \A j \in Indices : i <= j
                 w   == V3[idx]
             IN V2' = [V2 EXCEPT ![task] = done, ![w] = wakeup]

(* A5: a woken task locks the lock, becomes acquired, and removes itself  *)
(* from the waiter sequence.                                              *)
A5(task) ==
  /\ V2[task] = wakeup
  /\ V1' = locked
  /\ V2' = [V2 EXCEPT ![task] = acquired]
  /\ V3' = SelectSeq(V3, LAMBDA x : x # task)

(* A2: cancellation, the modeled fault.  No state precondition; it        *)
(* changes only the chosen task's state, to canceled.                     *)
A2(task) ==
  /\ V2' = [V2 EXCEPT ![task] = canceled]
  /\ V1' = V1
  /\ V3' = V3

(* A3: the designated termination stutter step, enabled once every task   *)
(* is done or canceled.                                                   *)
A3 ==
  /\ \A t \in Tasks : V2[t] \in {done, canceled}
  /\ UNCHANGED vars

Next ==
  \/ \E task \in Tasks : A1(task) \/ A4(task) \/ A5(task) \/ A2(task)
  \/ A3

(* O5: the fairness conjunct used by Spec.  Acquisition, release, and     *)
(* wakeup are weakly fair for every task; cancellation is not fair.       *)
O5 ==
  /\ \A t \in Tasks : WF_vars(A1(t))
  /\ \A t \in Tasks : WF_vars(A4(t))
  /\ \A t \in Tasks : WF_vars(A5(t))

Spec == Init /\ [][Next]_vars /\ O5

----------------------------------------------------------------------------
(* O1: type correctness for the lock state and every task's state.        *)
O1 ==
  /\ V1 \in LockStates
  /\ V2 \in [Tasks -> TaskStates]
  /\ V3 \in Seq(Tasks)

(* O2: mutual exclusion -- no two distinct tasks are acquired at once.     *)
O2 ==
  \A t1, t2 \in Tasks : (V2[t1] = acquired /\ V2[t2] = acquired) => t1 = t2

(* O3: termination -- every task eventually completes or is canceled.      *)
O3 == \A t \in Tasks : <>(V2[t] \in {done, canceled})

(* O4: unlock-progress -- once acquired, the lock is eventually released.  *)
(* Intentionally not required by this buggy variant: canceling the holder *)
(* leaves the lock permanently locked, so this property can be violated.  *)
O4 == \A t \in Tasks : (V2[t] = acquired) ~> (V1 = unlocked)

============================================================================
