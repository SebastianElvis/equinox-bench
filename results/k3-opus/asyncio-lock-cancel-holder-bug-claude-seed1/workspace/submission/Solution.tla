-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Model of the historical (buggy) Python asyncio lock.                    *)
(*                                                                         *)
(* Every task tries to acquire the lock once and to release it once, but   *)
(* a task may be cancelled in any of its states -- including while it      *)
(* holds the lock.  Cancelling a holder neither unlocks the lock nor wakes *)
(* a waiter, and cancelled waiters are never removed from the waiter       *)
(* sequence, so this variant can deadlock.  That deadlock is an intended   *)
(* behaviour of the model, not a modelling error.                          *)
(*                                                                         *)
(*   V1 : the lock, either `locked' or `unlocked'                          *)
(*   V2 : the state of each task                                           *)
(*   V3 : the ordered sequence of waiters used by acquire and by wakeup    *)
(***************************************************************************)
EXTENDS Naturals, Sequences

CONSTANTS Tasks,                                        \* the set of tasks
          running, acquired, waiting, wakeup, canceled, done,  \* task states
          locked, unlocked                                     \* lock states

VARIABLES V3,        \* Seq(Tasks): the waiters, in arrival order
          V1,        \* the lock
          V2         \* [Tasks -> task states]

vars == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

(***************************************************************************)
(* The waiters that `release' still considers live: the sequence is only   *)
(* filtered conceptually, the real sequence V3 is left untouched (this is  *)
(* exactly what the historical `_wake_up_first' does).                     *)
(***************************************************************************)
LiveWaiters == SelectSeq(V3, LAMBDA w : V2[w] # canceled)

(* No task is currently marked for wakeup. *)
NoWakeup == \A t \in Tasks : V2[t] # wakeup

-----------------------------------------------------------------------------
(***************************************************************************)
(*                              Initial state                              *)
(***************************************************************************)
Init ==
    /\ V2 = [t \in Tasks |-> running]
    /\ V1 = unlocked
    /\ V3 = <<>>

-----------------------------------------------------------------------------
(***************************************************************************)
(* A1(task): the acquire attempt of a running task.  The fast path is      *)
(* taken only when nobody has been marked for wakeup, the waiter sequence  *)
(* is empty and the lock is free; otherwise the task blocks and is         *)
(* appended to the waiter sequence.                                        *)
(***************************************************************************)
A1(task) ==
    /\ V2[task] = running
    /\ IF NoWakeup /\ V3 = <<>> /\ V1 = unlocked
         THEN /\ V1' = locked
              /\ V2' = [V2 EXCEPT ![task] = acquired]
              /\ UNCHANGED V3
         ELSE /\ V2' = [V2 EXCEPT ![task] = waiting]
              /\ V3' = Append(V3, task)
              /\ UNCHANGED V1

(***************************************************************************)
(* A4(task): release.  The lock is unlocked, the holder is done, and the   *)
(* first waiter that has not been cancelled is marked for wakeup.  The     *)
(* waiter sequence itself is NOT modified here.                            *)
(***************************************************************************)
A4(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ V2' = IF Len(LiveWaiters) > 0
               THEN [V2 EXCEPT ![task] = done, ![LiveWaiters[1]] = wakeup]
               ELSE [V2 EXCEPT ![task] = done]
    /\ UNCHANGED V3

(***************************************************************************)
(* A5(task): a woken task resumes, takes the lock and removes itself from  *)
(* the waiter sequence.                                                    *)
(***************************************************************************)
A5(task) ==
    /\ V2[task] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = SelectSeq(V3, LAMBDA w : w # task)

(***************************************************************************)
(* A2(task): cancellation, the modelled fault.  It has no precondition at  *)
(* all: a running, waiting, woken, acquired, done or already cancelled     *)
(* task may be cancelled.  Nothing but the task's own state changes -- in  *)
(* particular a cancelled holder leaves the lock locked and wakes nobody.  *)
(***************************************************************************)
A2(task) ==
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

(***************************************************************************)
(* O5: every task has finished or has been cancelled.                      *)
(***************************************************************************)
O5 == \A t \in Tasks : V2[t] \in {done, canceled}

(***************************************************************************)
(* A3: the designated termination stutter step.                            *)
(***************************************************************************)
A3 ==
    /\ O5
    /\ UNCHANGED vars

Next ==
    \/ \E task \in Tasks : A1(task) \/ A4(task) \/ A5(task) \/ A2(task)
    \/ A3

(***************************************************************************)
(* Acquisition, release and wakeup are weakly fair for every task;         *)
(* cancellation is not fair.  Ordinary stuttering is allowed.              *)
(***************************************************************************)
Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A t \in Tasks : WF_vars(A1(t)) /\ WF_vars(A4(t)) /\ WF_vars(A5(t))

-----------------------------------------------------------------------------
(***************************************************************************)
(*                               Properties                                *)
(***************************************************************************)

(* O1: type correctness of the task states and of the lock. *)
O1 ==
    /\ V2 \in [Tasks -> TaskStates]
    /\ V1 \in LockStates

(* O2: mutual exclusion -- at most one task holds the lock. *)
O2 ==
    \A t1, t2 \in Tasks : (t1 # t2) => ~(V2[t1] = acquired /\ V2[t2] = acquired)

(* O3: termination -- every task eventually finishes or is cancelled.      *)
(* This variant does not satisfy O3: cancelling the holder, or cancelling  *)
(* a waiter that stays in the waiter sequence, deadlocks the remaining     *)
(* tasks.  It is therefore stated but not checked.                         *)
O3 == <>(\A t \in Tasks : V2[t] \in {done, canceled})

(* O4: unlock progress -- a locked lock is eventually released.  Also not  *)
(* required of this variant, since cancelling the holder violates it.      *)
O4 == (V1 = locked) ~> (V1 = unlocked)

=============================================================================
