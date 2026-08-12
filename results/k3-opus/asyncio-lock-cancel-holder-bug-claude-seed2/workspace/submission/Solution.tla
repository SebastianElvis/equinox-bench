-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Model of the historical (buggy) Python asyncio lock.                    *)
(*                                                                         *)
(* Every task of the fixed set `Tasks' tries to acquire the lock once and  *)
(* to release it once.  A task may be canceled at any moment, in any of    *)
(* its states, including while it holds the lock.  Canceling the holder     *)
(* neither unlocks the lock nor wakes a waiter, which is exactly the       *)
(* documented deadlock of this variant.                                    *)
(*                                                                         *)
(*   V1 : the lock, either `locked' or `unlocked'                          *)
(*   V2 : task -> task state                                               *)
(*   V3 : the ordered sequence of waiters used by acquisition and wakeup   *)
(***************************************************************************)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Tasks,                                       \* the set of tasks
          running, acquired, waiting, wakeup,          \* task states
          canceled, done,
          locked, unlocked                             \* lock states

VARIABLES V3,       \* waiters : sequence of tasks queued on the lock
          V1,       \* lock    : locked / unlocked
          V2        \* state   : task -> task state

O5 == <<V1, V2, V3>>
vars == O5

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

-----------------------------------------------------------------------------
(***************************************************************************)
(* Helpers on the waiter sequence.                                         *)
(***************************************************************************)

\* A waiter whose task has not been canceled is still eligible for a wakeup.
NotCanceled(t) == V2[t] # canceled

\* The waiter sequence, conceptually filtered down to the eligible waiters.
Pending == SelectSeq(V3, NotCanceled)

\* list.remove(): drop the first occurrence of `t' from the sequence `s'.
RECURSIVE Remove(_, _)
Remove(s, t) == IF s = <<>>
                  THEN <<>>
                  ELSE IF Head(s) = t
                         THEN Tail(s)
                         ELSE <<Head(s)>> \o Remove(Tail(s), t)

\* No task has already been marked for wakeup by a release.
NoWakeupPending == \A t \in Tasks : V2[t] # wakeup

-----------------------------------------------------------------------------
(***************************************************************************)
(* Initial predicate.                                                      *)
(***************************************************************************)

Init == /\ V2 = [t \in Tasks |-> running]
        /\ V1 = unlocked
        /\ V3 = <<>>

-----------------------------------------------------------------------------
(***************************************************************************)
(* Actions.                                                                *)
(***************************************************************************)

\* Acquire: a running task takes the lock straight away when nobody has been
\* marked for wakeup, no waiter is queued and the lock is free; otherwise it
\* becomes a waiter and is appended to the waiter sequence.
A1(task) ==
    /\ V2[task] = running
    /\ IF /\ NoWakeupPending
          /\ V3 = <<>>
          /\ V1 = unlocked
         THEN /\ V1' = locked
              /\ V2' = [V2 EXCEPT ![task] = acquired]
              /\ UNCHANGED V3
         ELSE /\ V2' = [V2 EXCEPT ![task] = waiting]
              /\ V3' = Append(V3, task)
              /\ UNCHANGED V1

\* Release: unlock the lock, mark the holder done and mark the first waiter
\* that is not canceled for wakeup.  The waiter sequence itself is left
\* untouched -- the woken task removes itself from it later on.
A4(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ V2' = IF Pending = <<>>
               THEN [V2 EXCEPT ![task] = done]
               ELSE [V2 EXCEPT ![task] = done, ![Head(Pending)] = wakeup]
    /\ UNCHANGED V3

\* Wakeup: a task that has been marked for wakeup locks the lock, becomes the
\* holder and removes itself from the waiter sequence.
A5(task) ==
    /\ V2[task] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = Remove(V3, task)

\* Cancellation, the modeled fault: it may strike any task in any state and
\* changes nothing but that task's state.  In particular, canceling the holder
\* leaves the lock locked and wakes nobody.
A2(task) ==
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V1, V3>>

\* Terminating: the designated stutter step, enabled once every task has
\* finished or has been canceled.
A3 ==
    /\ \A t \in Tasks : V2[t] \in {done, canceled}
    /\ UNCHANGED vars

-----------------------------------------------------------------------------
(***************************************************************************)
(* Next-state relation and specification.                                  *)
(***************************************************************************)

Next == \/ \E task \in Tasks : \/ A1(task)
                               \/ A4(task)
                               \/ A5(task)
                               \/ A2(task)
        \/ A3

\* Acquisition, release and wakeup are weakly fair for every task;
\* cancellation is not fair.
Fairness == \A task \in Tasks : /\ WF_vars(A1(task))
                                /\ WF_vars(A4(task))
                                /\ WF_vars(A5(task))

Spec == Init /\ [][Next]_vars /\ Fairness

-----------------------------------------------------------------------------
(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)

\* Type correctness.
TypeOK == /\ V2 \in [Tasks -> TaskStates]
          /\ V1 \in LockStates
          /\ \A i \in 1..Len(V3) : V3[i] \in Tasks

\* Mutual exclusion: at most one task holds the lock.
MutualExclusion ==
    \A t1, t2 \in Tasks : (t1 # t2) => ~(V2[t1] = acquired /\ V2[t2] = acquired)

\* Termination: every task eventually finishes or is canceled.
Termination == <>[](\A t \in Tasks : V2[t] \in {done, canceled})

\* Unlock progress: a locked lock is eventually unlocked again.  This variant
\* deliberately does not require it: canceling the holder violates it.
EventuallyUnlocked == (V1 = locked) ~> (V1 = unlocked)

O4 == TypeOK
O2 == MutualExclusion
O3 == Termination
O1 == EventuallyUnlocked

=============================================================================
