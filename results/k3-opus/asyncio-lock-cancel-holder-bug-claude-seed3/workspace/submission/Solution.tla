------------------------------- MODULE Solution -------------------------------
(***************************************************************************)
(* Model of the historical (buggy) Python asyncio lock.                    *)
(*                                                                         *)
(* Every task tries to acquire the lock once and release it once.          *)
(* Cancellation may strike a task in any state, including while the task   *)
(* holds the lock; the release path never runs for such a task, so the     *)
(* lock stays locked forever and the remaining waiters deadlock.  That     *)
(* deadlock is an intended behaviour of this variant.                      *)
(*                                                                         *)
(* Observable interface:                                                   *)
(*   variables  V3 (waiter sequence), V1 (lock state), V2 (task states)    *)
(*   actions    A1 acquire, A4 release, A5 wakeup, A2 cancel, A3 terminate *)
(***************************************************************************)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Tasks,                                \* the fixed set of tasks
          running, acquired, waiting, wakeup,   \* task states
          canceled, done,
          locked, unlocked                      \* lock states

VARIABLES V3,   \* ordered sequence of waiting tasks
          V1,   \* lock state: locked or unlocked
          V2    \* task state: [Tasks -> TaskStates]

O5 == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}

-----------------------------------------------------------------------------

(***************************************************************************)
(* Helpers.  A release filters the waiter sequence to skip waiters that    *)
(* have been canceled, but -- and this is part of the modelled bug -- it   *)
(* leaves the sequence itself untouched.                                   *)
(***************************************************************************)
NotCanceled(t) == V2[t] # canceled

LiveWaiters == SelectSeq(V3, NotCanceled)

NoWakeupPending == \A t \in Tasks : V2[t] # wakeup

-----------------------------------------------------------------------------

Init == /\ V2 = [t \in Tasks |-> running]
        /\ V1 = unlocked
        /\ V3 = <<>>

(***************************************************************************)
(* A1(task): a running task attempts to acquire the lock.  It succeeds     *)
(* immediately only when nobody has been marked for wakeup, the waiter     *)
(* sequence is empty and the lock is unlocked; otherwise the task is       *)
(* appended to the waiter sequence and blocks.                             *)
(***************************************************************************)
A1(task) ==
    /\ V2[task] = running
    /\ IF /\ NoWakeupPending
          /\ V3 = <<>>
          /\ V1 = unlocked
         THEN /\ V1' = locked
              /\ V2' = [V2 EXCEPT ![task] = acquired]
              /\ UNCHANGED V3
         ELSE /\ V3' = Append(V3, task)
              /\ V2' = [V2 EXCEPT ![task] = waiting]
              /\ UNCHANGED V1

(***************************************************************************)
(* A2(task): cancellation, the modelled fault.  It has no precondition at  *)
(* all and only changes the state of the chosen task.  Cancelling the      *)
(* holder neither unlocks the lock nor wakes a waiter.                     *)
(***************************************************************************)
A2(task) ==
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V1, V3>>

(***************************************************************************)
(* A3: the designated termination stutter step, enabled once every task    *)
(* is done or canceled.                                                    *)
(***************************************************************************)
A3 ==
    /\ \A t \in Tasks : V2[t] \in {done, canceled}
    /\ UNCHANGED O5

(***************************************************************************)
(* A4(task): the holder releases the lock.  The lock becomes unlocked, the *)
(* holder is done, and the first waiter that is not canceled -- if any --  *)
(* is marked for wakeup.  The waiter sequence is left unchanged.           *)
(***************************************************************************)
A4(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ V2' = IF Len(LiveWaiters) > 0
                THEN [V2 EXCEPT ![task] = done, ![LiveWaiters[1]] = wakeup]
                ELSE [V2 EXCEPT ![task] = done]
    /\ UNCHANGED V3

(***************************************************************************)
(* A5(task): a task marked for wakeup finishes acquiring: it locks the     *)
(* lock, becomes acquired, and removes itself from the waiter sequence.    *)
(***************************************************************************)
A5(task) ==
    /\ V2[task] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = SelectSeq(V3, LAMBDA t : t # task)

-----------------------------------------------------------------------------

Next == \/ \E task \in Tasks : \/ A1(task)
                               \/ A4(task)
                               \/ A5(task)
                               \/ A2(task)
        \/ A3

(***************************************************************************)
(* Acquisition, release and wakeup are weakly fair for every task.         *)
(* Cancellation is a fault and therefore not fair.  Ordinary stuttering    *)
(* remains permitted.                                                      *)
(***************************************************************************)
Spec == /\ Init
        /\ [][Next]_O5
        /\ \A task \in Tasks : /\ WF_O5(A1(task))
                               /\ WF_O5(A4(task))
                               /\ WF_O5(A5(task))

-----------------------------------------------------------------------------

(***************************************************************************)
(* Properties.                                                             *)
(*                                                                         *)
(*   O4  type correctness of the task and lock states                      *)
(*   O2  mutual exclusion                                                  *)
(*   O3  termination: every task eventually completes or is canceled       *)
(*   O1  unlock progress -- deliberately NOT required by this variant,     *)
(*       since cancelling the holder leaves the lock locked forever        *)
(***************************************************************************)
O4 == /\ V2 \in [Tasks -> TaskStates]
      /\ V1 \in {locked, unlocked}

O2 == \A t1, t2 \in Tasks :
         (t1 # t2) => ~(V2[t1] = acquired /\ V2[t2] = acquired)

O3 == <>(\A t \in Tasks : V2[t] \in {done, canceled})

O1 == (V1 = locked) ~> (V1 = unlocked)

=============================================================================
