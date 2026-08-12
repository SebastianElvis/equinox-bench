--------------------------------- MODULE Solution ---------------------------------
(***************************************************************************)
(* Historical Python asyncio lock variant.  Cancellation is restricted to  *)
(* tasks that are already waiting for the lock, and a canceled waiter      *)
(* keeps its entry in the ordered waiter sequence.  That retained entry is *)
(* the intentional defect: it can leave the lock unlocked while every      *)
(* remaining running task is still forced onto the waiter sequence, which  *)
(* reproduces the documented stale-waiter deadlock.                        *)
(***************************************************************************)
EXTENDS Naturals, Sequences

CONSTANTS Tasks,                                     \* the set of tasks
          running, acquired, waiting, wakeup,        \* task states
          canceled, done,
          locked, unlocked                           \* lock states

VARIABLES V3,          \* ordered sequence of waiting task identifiers
          V1,          \* the lock: locked or unlocked
          V2           \* task -> task state

vars == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

(***************************************************************************)
(* Helpers over the waiter sequence.                                       *)
(***************************************************************************)

\* Some task has already been marked for wakeup by a release.
PendingWakeup == \E t \in Tasks : V2[t] = wakeup

\* Indices of waiter entries that are not stale (i.e. not canceled).
LiveWaiterIndices == {i \in 1..Len(V3) : V2[V3[i]] # canceled}

\* Position of the first noncanceled waiter; used only when one exists.
FirstLiveIndex ==
    CHOOSE i \in LiveWaiterIndices : \A j \in LiveWaiterIndices : i =< j

\* The woken task removes its own entry from the sequence.
DropWaiter(seq, t) == SelectSeq(seq, LAMBDA x : x # t)

(***************************************************************************)
(* Initial predicate: every task running, lock free, no waiters.           *)
(***************************************************************************)
Init ==
    /\ V2 = [t \in Tasks |-> running]
    /\ V1 = unlocked
    /\ V3 = <<>>

(***************************************************************************)
(* Historical acquisition.  A running task takes the lock immediately only *)
(* when no task is marked for wakeup, the waiter sequence is empty and the *)
(* lock is unlocked.  Otherwise it becomes a waiter and is appended to the *)
(* sequence -- even when the lock is unlocked and the sequence holds only  *)
(* canceled entries.                                                       *)
(***************************************************************************)
Acquire(task) ==
    /\ V2[task] = running
    /\ IF /\ ~PendingWakeup
          /\ V3 = <<>>
          /\ V1 = unlocked
         THEN /\ V1' = locked
              /\ V2' = [V2 EXCEPT ![task] = acquired]
              /\ V3' = V3
         ELSE /\ V1' = V1
              /\ V2' = [V2 EXCEPT ![task] = waiting]
              /\ V3' = Append(V3, task)

(***************************************************************************)
(* Release unlocks the lock and completes the holder.  When a noncanceled  *)
(* waiter exists, the first one is marked for wakeup.  No waiter entry is  *)
(* ever removed here, so canceled entries stay behind.                     *)
(***************************************************************************)
Release(task) ==
    /\ V2[task] = acquired
    /\ V1 = locked
    /\ V1' = unlocked
    /\ V3' = V3
    /\ IF LiveWaiterIndices # {}
         THEN V2' = [V2 EXCEPT ![task] = done,
                                ![V3[FirstLiveIndex]] = wakeup]
         ELSE V2' = [V2 EXCEPT ![task] = done]

(***************************************************************************)
(* Wakeup completion: the woken task acquires the lock and removes its own *)
(* entry from the waiter sequence.                                         *)
(***************************************************************************)
Wakeup(task) ==
    /\ V2[task] = wakeup
    /\ V1 = unlocked
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = DropWaiter(V3, task)

(***************************************************************************)
(* Waiting-only cancellation.  The canceled task keeps its sequence entry. *)
(***************************************************************************)
Cancel(task) ==
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V1, V3>>

\* Observable action signature.
A1(task) == Cancel(task)

(***************************************************************************)
(* Termination stutter, enabled once every task is done or canceled.       *)
(***************************************************************************)
AllFinished == \A t \in Tasks : V2[t] \in {done, canceled}

Terminated == AllFinished /\ UNCHANGED vars

Next ==
    \E task \in Tasks :
        \/ Cancel(task)
        \/ Acquire(task)
        \/ Release(task)
        \/ Wakeup(task)
        \/ Terminated

(***************************************************************************)
(* Acquisition, release and wakeup are weakly fair for every task;         *)
(* cancellation is not fair.  Ordinary stuttering stays allowed.           *)
(***************************************************************************)
Fairness ==
    \A task \in Tasks :
        /\ WF_vars(Acquire(task))
        /\ WF_vars(Release(task))
        /\ WF_vars(Wakeup(task))

Spec == Init /\ [][Next]_vars /\ Fairness

(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)
TypeOK ==
    /\ V2 \in [Tasks -> TaskStates]
    /\ V1 \in LockStates
    /\ V3 \in Seq(Tasks)

MutualExclusion ==
    \A t1, t2 \in Tasks :
        (t1 # t2) => ~(V2[t1] = acquired /\ V2[t2] = acquired)

\* Every task eventually finishes.  The stale-waiter defect breaks this.
Termination == <>(\A t \in Tasks : V2[t] \in {done, canceled})

\* A held lock is eventually released.
LockProgress == [](V1 = locked => <>(V1 = unlocked))

O1 == TypeOK
O2 == MutualExclusion
O3 == Termination
O4 == LockProgress

===================================================================================
