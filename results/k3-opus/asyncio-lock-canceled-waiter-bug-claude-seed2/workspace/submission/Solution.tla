-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Historical Python asyncio Lock variant.                                 *)
(*                                                                         *)
(* Cancellation is restricted to tasks that are already waiting for the    *)
(* lock.  A canceled waiter keeps its entry in the ordered waiter          *)
(* sequence, and the fast path of acquire() requires that sequence to be   *)
(* empty.  A running task that meets an unlocked lock and a sequence that  *)
(* holds nothing but canceled entries therefore still enqueues itself and  *)
(* blocks forever: the documented stale-waiter deadlock.                   *)
(***************************************************************************)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Tasks,                                        \* the set of tasks
          running, acquired, waiting, wakeup,           \* task states
          canceled, done,
          locked, unlocked                              \* lock states

VARIABLES V3,           \* ordered sequence of waiter tasks
          V1,           \* the lock: locked / unlocked
          V2            \* task -> task state

vars == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}

-----------------------------------------------------------------------------
(* Helper operators.                                                       *)

(* Sequence obtained by deleting the element at position i. *)
RemoveAt(s, i) == SubSeq(s, 1, i - 1) \o SubSeq(s, i + 1, Len(s))

(* Position of task t inside the waiter sequence (t occurs at most once). *)
IndexOf(s, t) == CHOOSE i \in 1 .. Len(s) : s[i] = t

(* Positions of waiters that have not been canceled. *)
LiveWaiters == {i \in 1 .. Len(V3) : V2[V3[i]] # canceled}

(* Position of the first noncanceled waiter. *)
FirstLive == CHOOSE i \in LiveWaiters : \A j \in LiveWaiters : i =< j

(* Is some task already marked for wakeup? *)
PendingWakeup == \E t \in Tasks : V2[t] = wakeup

(* Guard of the historical fast path of acquire(). *)
FastPath == /\ ~PendingWakeup
            /\ V3 = <<>>
            /\ V1 = unlocked

AllFinished == \A t \in Tasks : V2[t] \in {done, canceled}

-----------------------------------------------------------------------------
(* Actions.                                                                *)

(* A waiting task is canceled.  Its entry stays in the waiter sequence:    *)
(* this retention is the historical defect.                                *)
Cancel(t) == /\ V2[t] = waiting
             /\ V2' = [V2 EXCEPT ![t] = canceled]
             /\ UNCHANGED <<V1, V3>>

(* acquire() as it was written historically.  The lock is taken at once    *)
(* only when nobody is marked for wakeup, the waiter sequence is empty and *)
(* the lock is free; otherwise the task enqueues itself and waits.         *)
Acquire(t) ==
  /\ V2[t] = running
  /\ IF FastPath
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![t] = acquired]
            /\ UNCHANGED V3
       ELSE /\ V2' = [V2 EXCEPT ![t] = waiting]
            /\ V3' = Append(V3, t)
            /\ UNCHANGED V1

(* release() unlocks, finishes the holder and marks the first noncanceled  *)
(* waiter for wakeup, if there is one.  No waiter entry is removed.        *)
Release(t) ==
  /\ V2[t] = acquired
  /\ V1' = unlocked
  /\ V2' = IF LiveWaiters # {}
             THEN [V2 EXCEPT ![t] = done, ![V3[FirstLive]] = wakeup]
             ELSE [V2 EXCEPT ![t] = done]
  /\ UNCHANGED V3

(* The woken task completes its acquire(): it takes the lock and removes   *)
(* its own entry from the waiter sequence.                                 *)
Wakeup(t) ==
  /\ V2[t] = wakeup
  /\ V1' = locked
  /\ V2' = [V2 EXCEPT ![t] = acquired]
  /\ V3' = RemoveAt(V3, IndexOf(V3, t))

(* Termination stutter, enabled once every task is done or canceled.       *)
Terminating == /\ AllFinished
               /\ UNCHANGED vars

-----------------------------------------------------------------------------
(* Initial state, next-state relation, specification.                      *)

Init == /\ V2 = [t \in Tasks |-> running]
        /\ V1 = unlocked
        /\ V3 = <<>>

A1(task) == \/ Cancel(task)
            \/ Acquire(task)
            \/ Release(task)
            \/ Wakeup(task)
            \/ Terminating

Next == \E task \in Tasks : A1(task)

(* Acquisition, release and wakeup are weakly fair for every task.         *)
(* Cancellation is not fair.  Ordinary stuttering stays permitted.         *)
Fairness == \A t \in Tasks : /\ WF_vars(Acquire(t))
                             /\ WF_vars(Release(t))
                             /\ WF_vars(Wakeup(t))

Spec == Init /\ [][Next]_vars /\ Fairness

-----------------------------------------------------------------------------
(* Properties.                                                             *)

(* O1: type correctness. *)
O1 == /\ V1 \in {locked, unlocked}
      /\ V2 \in [Tasks -> TaskStates]
      /\ V3 \in Seq(Tasks)

(* O2: mutual exclusion -- at most one task holds the lock, and the lock   *)
(* is locked exactly while some task holds it.                            *)
O2 == /\ \A t1, t2 \in Tasks :
            (V2[t1] = acquired /\ V2[t2] = acquired) => (t1 = t2)
      /\ (\E t \in Tasks : V2[t] = acquired) => (V1 = locked)

(* O3: termination -- every task eventually finishes or is canceled.       *)
(* This property is violated by the stale-waiter deadlock.                 *)
O3 == <>AllFinished

(* O4: lock progress -- a locked lock eventually becomes unlocked.         *)
O4 == (V1 = locked) ~> (V1 = unlocked)

TypeOK == O1
MutualExclusion == O2
Termination == O3
LockProgress == O4

=============================================================================
