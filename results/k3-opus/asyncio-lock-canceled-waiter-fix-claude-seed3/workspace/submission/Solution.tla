-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Python asyncio Lock, *after* the canceled-waiter fix.                    *)
(*                                                                         *)
(* The buggy variant let a running task acquire an unlocked lock only when  *)
(* the waiter sequence was empty, so waiter entries left behind by canceled *)
(* tasks blocked every later acquisition forever.  The fixed acquisition    *)
(* guard ignores such stale entries: a waiter sequence whose whole range is *)
(* canceled is just as good as an empty one.                                *)
(*                                                                         *)
(* Everything else is inherited from the buggy model: cancellation applies  *)
(* to waiting tasks only, canceled entries stay in the sequence, release    *)
(* marks the first noncanceled waiter for wakeup, and the woken task later  *)
(* takes the lock and removes its own entry.                                *)
(***************************************************************************)
EXTENDS Naturals, Sequences

CONSTANTS Tasks,                          \* the set of tasks
          running, acquired, waiting,     \* task states
          wakeup, canceled, done,
          locked, unlocked                \* lock states

VARIABLES V3,   \* waiter sequence: FIFO order, may retain canceled tasks
          V1,   \* lock state: locked or unlocked
          V2    \* task state: V2[t] is the state of task t

vars == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}

------------------------------------------------------------------------------
(***************************************************************************)
(* Helpers.                                                                *)
(***************************************************************************)

\* Every task named in the sequence f is canceled (vacuously true for <<>>).
\* This is the guard repaired by the fix.
AllCanceled(f) == \A i \in DOMAIN f : V2[f[i]] = canceled

\* No task is currently marked for wakeup.
NoWakeup == \A t \in Tasks : V2[t] # wakeup

\* Indices of the noncanceled entries of the waiter sequence.
LiveWaiters == {i \in DOMAIN V3 : V2[V3[i]] # canceled}

\* The waiter sequence without task t; t occurs at most once in V3.
Drop(t) ==
    LET i == CHOOSE k \in DOMAIN V3 : V3[k] = t
    IN  SubSeq(V3, 1, i - 1) \o SubSeq(V3, i + 1, Len(V3))

------------------------------------------------------------------------------
(***************************************************************************)
(* Initial predicate.                                                      *)
(***************************************************************************)

Init == /\ V2 = [t \in Tasks |-> running]
        /\ V1 = unlocked
        /\ V3 = <<>>

------------------------------------------------------------------------------
(***************************************************************************)
(* Actions.                                                                *)
(***************************************************************************)

\* Fixed acquisition.  A running task takes an unlocked lock at once when no
\* wakeup is pending and every queued waiter is canceled; otherwise it queues.
Acquire(task) ==
    /\ V2[task] = running
    /\ IF /\ NoWakeup
          /\ V1 = unlocked
          /\ AllCanceled(V3)
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ UNCHANGED V3
       ELSE /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ V3' = Append(V3, task)
            /\ UNCHANGED V1

\* Release: unlock, finish the holder, and mark the first noncanceled waiter
\* for wakeup.  The waiter sequence itself is left untouched.
Release(task) ==
    /\ V2[task] = acquired
    /\ V1 = locked
    /\ V1' = unlocked
    /\ V2' = IF LiveWaiters = {}
             THEN [V2 EXCEPT ![task] = done]
             ELSE LET first == CHOOSE i \in LiveWaiters :
                                   \A j \in LiveWaiters : i =< j
                  IN  [V2 EXCEPT ![task] = done, ![V3[first]] = wakeup]
    /\ UNCHANGED V3

\* Wakeup completion: the woken task takes the lock and dequeues itself.
Wakeup(task) ==
    /\ V2[task] = wakeup
    /\ V1 = unlocked
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = Drop(task)

\* Cancellation: only a waiting task may be canceled, and its stale waiter
\* entry is kept.
Cancel(task) ==
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V1, V3>>

\* Termination stutter, enabled once every task is done or canceled.
Terminated ==
    /\ \A t \in Tasks : V2[t] \in {done, canceled}
    /\ UNCHANGED vars

------------------------------------------------------------------------------
(***************************************************************************)
(* Next-state relation and specification.                                  *)
(***************************************************************************)

Next == \/ \E task \in Tasks : \/ Acquire(task)
                               \/ Cancel(task)
                               \/ Release(task)
                               \/ Wakeup(task)
        \/ Terminated

\* Acquisition, release and wakeup are weakly fair; cancellation is not.
Fairness == \A task \in Tasks : /\ WF_vars(Acquire(task))
                                /\ WF_vars(Release(task))
                                /\ WF_vars(Wakeup(task))

Spec == Init /\ [][Next]_vars /\ Fairness

------------------------------------------------------------------------------
(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)

TypeOK == /\ V2 \in [Tasks -> TaskStates]
          /\ V1 \in {locked, unlocked}
          /\ DOMAIN V3 = 1 .. Len(V3)
          /\ \A i \in DOMAIN V3 : V3[i] \in Tasks

\* At most one task holds the lock, and it is held exactly when locked.
MutualExclusion ==
    /\ \A t1, t2 \in Tasks : (V2[t1] = acquired /\ V2[t2] = acquired) => t1 = t2
    /\ (V1 = locked) <=> (\E t \in Tasks : V2[t] = acquired)

\* Lock progress: a locked lock is eventually unlocked again.
LockProgress == [](V1 = locked => <>(V1 = unlocked))

\* Termination: every task eventually reaches done or canceled.
Termination == <>(\A t \in Tasks : V2[t] \in {done, canceled})

------------------------------------------------------------------------------
(***************************************************************************)
(* Interface aliases for the declared observable names.                    *)
(***************************************************************************)

A1(task) == Acquire(task)
O1 == TypeOK
O2 == MutualExclusion
O3(f) == AllCanceled(f)
O4 == LockProgress
O5 == Termination

===============================================================================
