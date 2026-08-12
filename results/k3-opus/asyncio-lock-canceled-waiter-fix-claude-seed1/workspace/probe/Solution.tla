-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Model of the historical Python asyncio lock *after* the canceled-waiter  *)
(* fix.  Cancellation is still restricted to waiting tasks and a canceled   *)
(* task keeps its entry in the waiter sequence, but such stale entries no   *)
(* longer block the immediate acquisition of an otherwise free lock: a      *)
(* running task may take the lock whenever every task named in the waiter   *)
(* sequence is canceled, not only when that sequence is empty.              *)
(*                                                                          *)
(*   V1 -- the lock:            locked / unlocked                           *)
(*   V2 -- the task states:     running / acquired / waiting / wakeup /     *)
(*                              canceled / done                             *)
(*   V3 -- the waiter sequence: FIFO order, may retain canceled tasks       *)
(***************************************************************************)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Tasks,                       \* the set of tasks
          running, acquired, waiting, wakeup, canceled, done,   \* task states
          locked, unlocked                                      \* lock states

VARIABLES V3,                          \* sequence of waiting/canceled tasks
          V1,                          \* lock state
          V2                           \* task -> task state

vars == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

TypeOK ==
    /\ V1 \in LockStates
    /\ V2 \in [Tasks -> TaskStates]
    /\ V3 \in Seq(Tasks)

(***************************************************************************)
(* The set of tasks named by a waiter sequence (its range).                 *)
(***************************************************************************)
Range(f) == {f[i] : i \in DOMAIN f}

(***************************************************************************)
(* Removes every occurrence of a task from a waiter sequence.  A task is    *)
(* appended at most once, so this removes exactly its own entry.            *)
(***************************************************************************)
Remove(s, e) == SelectSeq(s, LAMBDA x : x # e)

(***************************************************************************)
(* Positions of the waiters that have not been canceled.                    *)
(***************************************************************************)
LiveWaiters == {i \in 1 .. Len(V3) : V2[V3[i]] # canceled}

(***************************************************************************)
(* No task has been marked for wakeup yet: the lock handoff of a preceding  *)
(* release has not completed.                                               *)
(***************************************************************************)
NoWakeup == \A t \in Tasks : V2[t] # wakeup

(***************************************************************************)
(* Every task named in the waiter sequence has been canceled; the stale     *)
(* entries are ignored by the fixed acquisition guard.                      *)
(***************************************************************************)
AllWaitersCanceled == \A t \in Range(V3) : V2[t] = canceled

-----------------------------------------------------------------------------
(***************************************************************************)
(*                              Actions                                     *)
(***************************************************************************)

(***************************************************************************)
(* Initially every task is running, the lock is unlocked, and no task is    *)
(* waiting.                                                                 *)
(***************************************************************************)
Init ==
    /\ V2 = [t \in Tasks |-> running]
    /\ V1 = unlocked
    /\ V3 = <<>>

(***************************************************************************)
(* The fixed acquisition.  A running task takes the lock at once when no    *)
(* task is marked for wakeup, the lock is unlocked and every task named in  *)
(* the waiter sequence is canceled.  Otherwise it becomes a waiter and is   *)
(* appended to the sequence.                                                *)
(***************************************************************************)
Acquire(task) ==
    /\ V2[task] = running
    /\ NoWakeup
    /\ \/ /\ V1 = unlocked
          /\ AllWaitersCanceled
          /\ V1' = locked
          /\ V2' = [V2 EXCEPT ![task] = acquired]
          /\ UNCHANGED V3
       \/ /\ \/ V1 = locked
             \/ ~AllWaitersCanceled
          /\ V2' = [V2 EXCEPT ![task] = waiting]
          /\ V3' = Append(V3, task)
          /\ UNCHANGED V1

(***************************************************************************)
(* Release unlocks the lock, completes the holder and marks the first       *)
(* noncanceled waiter (if any) for wakeup.  The waiter sequence is left     *)
(* untouched: the woken task removes its own entry.                         *)
(***************************************************************************)
Release(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ IF LiveWaiters # {}
         THEN LET i == CHOOSE j \in LiveWaiters : \A k \in LiveWaiters : j =< k
              IN  V2' = [V2 EXCEPT ![task] = done, ![V3[i]] = wakeup]
         ELSE V2' = [V2 EXCEPT ![task] = done]
    /\ UNCHANGED V3

(***************************************************************************)
(* A task that has been marked for wakeup completes the handoff: it takes   *)
(* the lock and removes itself from the waiter sequence.                    *)
(***************************************************************************)
WakeUp(task) ==
    /\ V2[task] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = Remove(V3, task)

(***************************************************************************)
(* Only a waiting task may be canceled.  Its stale entry stays in the       *)
(* waiter sequence.                                                         *)
(***************************************************************************)
Cancel(task) ==
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V1, V3>>

(***************************************************************************)
(* Termination stutter, enabled once every task is done or canceled.        *)
(***************************************************************************)
Terminating ==
    /\ \A t \in Tasks : V2[t] \in {done, canceled}
    /\ UNCHANGED vars

Next ==
    \/ \E task \in Tasks :
         \/ Acquire(task)
         \/ Cancel(task)
         \/ Release(task)
         \/ WakeUp(task)
    \/ Terminating

(***************************************************************************)
(* Acquisition, release and wakeup are weakly fair for every task;          *)
(* cancellation is not fair.  Ordinary stuttering is permitted.             *)
(***************************************************************************)
Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A t \in Tasks : WF_vars(Acquire(t))
    /\ \A t \in Tasks : WF_vars(Release(t))
    /\ \A t \in Tasks : WF_vars(WakeUp(t))

-----------------------------------------------------------------------------
(***************************************************************************)
(*                             Properties                                   *)
(***************************************************************************)

MutualExclusion ==
    \A t1, t2 \in Tasks :
        (t1 # t2) => ~(V2[t1] = acquired /\ V2[t2] = acquired)

LockProgress == [](V1 = locked => <>(V1 = unlocked))

Termination == <>(\A t \in Tasks : V2[t] \in {done, canceled})

-----------------------------------------------------------------------------
(***************************************************************************)
(* Interface aliases.                                                       *)
(***************************************************************************)
A1(task) == Acquire(task)
O1 == TypeOK
O2 == MutualExclusion
O3(f) == Range(f)
O4 == LockProgress
O5 == Termination
=============================================================================
