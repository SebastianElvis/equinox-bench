-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Historical Python asyncio Lock: cancellation is possible only for tasks  *)
(* that are already waiting, and a canceled waiter is *not* removed from    *)
(* the ordered waiter sequence.  The retained stale entries are the         *)
(* intentional defect: they can keep the lock unlocked forever while every  *)
(* remaining running task is still forced onto the waiter sequence.         *)
(***************************************************************************)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Tasks,                                    \* the set of tasks
          running, acquired, waiting, wakeup,       \* task states
          canceled, done,
          locked, unlocked                          \* lock states

VARIABLES V3,   \* ordered sequence of waiter tasks
          V1,   \* lock state: locked / unlocked
          V2    \* task state of every task

vars == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

(***************************************************************************)
(* Helpers on the waiter sequence.                                         *)
(***************************************************************************)
Indices(s)       == 1 .. Len(s)
Contains(s, e)   == \E i \in Indices(s) : s[i] = e
IndexOf(s, e)    == CHOOSE i \in Indices(s) : s[i] = e
RemoveAt(s, i)   == SubSeq(s, 1, i - 1) \o SubSeq(s, i + 1, Len(s))
Remove(s, e)     == RemoveAt(s, IndexOf(s, e))

\* Indices of the waiter entries that have not been canceled.
LiveIndices      == {i \in Indices(V3) : V2[V3[i]] # canceled}
\* The earliest such entry: the waiter a release hands the lock to.
FirstLiveIndex   == CHOOSE i \in LiveIndices : \A j \in LiveIndices : i =< j
FirstLiveWaiter  == V3[FirstLiveIndex]

\* No task has been marked for wakeup by a release.
NoWakeupPending  == \A t \in Tasks : V2[t] # wakeup

\* The historical fast path: acquire without ever queueing.
FastPath         == NoWakeupPending /\ V3 = <<>> /\ V1 = unlocked

(***************************************************************************)
(* Initial state: every task running, lock free, no waiters.               *)
(***************************************************************************)
Init ==
    /\ V2 = [t \in Tasks |-> running]
    /\ V1 = unlocked
    /\ V3 = <<>>

(***************************************************************************)
(* Actions.                                                                *)
(***************************************************************************)

\* A running task tries to take the lock.  It succeeds immediately only when
\* nobody is marked for wakeup, the waiter sequence is empty and the lock is
\* free; otherwise it becomes a waiter and is appended -- even when the only
\* entries left in the sequence are canceled ones and the lock is unlocked.
Acquire(t) ==
    /\ V2[t] = running
    /\ \/ /\ FastPath
          /\ V1' = locked
          /\ V2' = [V2 EXCEPT ![t] = acquired]
          /\ UNCHANGED V3
       \/ /\ ~FastPath
          /\ V2' = [V2 EXCEPT ![t] = waiting]
          /\ V3' = Append(V3, t)
          /\ UNCHANGED V1

\* The holder releases: the lock becomes free, the holder finishes, and the
\* first noncanceled waiter (if any) is marked for wakeup.  No waiter entry
\* is removed here -- the woken task removes its own entry later.
Release(t) ==
    /\ V2[t] = acquired
    /\ V1 = locked
    /\ V1' = unlocked
    /\ V2' = IF LiveIndices # {}
               THEN [V2 EXCEPT ![t] = done, ![FirstLiveWaiter] = wakeup]
               ELSE [V2 EXCEPT ![t] = done]
    /\ UNCHANGED V3

\* A task marked for wakeup completes its acquisition and dequeues itself.
Wakeup(t) ==
    /\ V2[t] = wakeup
    /\ V1 = unlocked
    /\ Contains(V3, t)
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![t] = acquired]
    /\ V3' = Remove(V3, t)

\* Only a waiting task can be canceled, and its stale entry stays in V3.
Cancel(t) ==
    /\ V2[t] = waiting
    /\ V2' = [V2 EXCEPT ![t] = canceled]
    /\ UNCHANGED <<V1, V3>>

\* Everything is over: stutter so that terminated behaviors are infinite.
AllFinished == \A t \in Tasks : V2[t] \in {done, canceled}

Terminating ==
    /\ AllFinished
    /\ UNCHANGED vars

\* The per-task step of the next-state relation.
A1(task) ==
    \/ Cancel(task)
    \/ Acquire(task)
    \/ Release(task)
    \/ Wakeup(task)
    \/ Terminating

Next == \E task \in Tasks : A1(task)

(***************************************************************************)
(* Fairness: acquisition, release and wakeup are weakly fair for every      *)
(* task; cancellation is not fair.  Ordinary stuttering stays allowed.      *)
(***************************************************************************)
Fairness ==
    \A t \in Tasks :
        /\ WF_vars(Acquire(t))
        /\ WF_vars(Release(t))
        /\ WF_vars(Wakeup(t))

Spec == Init /\ [][Next]_vars /\ Fairness

(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)

\* O1: type correctness.
O1 ==
    /\ V2 \in [Tasks -> TaskStates]
    /\ V1 \in LockStates
    /\ V3 \in Seq(Tasks)

\* O2: mutual exclusion -- at most one task holds the lock, and the lock is
\* marked locked exactly while some task holds it.
O2 ==
    /\ Cardinality({t \in Tasks : V2[t] = acquired}) =< 1
    /\ (\E t \in Tasks : V2[t] = acquired) <=> (V1 = locked)

\* O3: termination -- every task eventually finishes or is canceled.  This is
\* the property broken by the retained stale waiter entries, so it is not
\* checked in Solution.cfg.
O3 == <>(\A t \in Tasks : V2[t] \in {done, canceled})

\* O4: lock progress -- a locked lock eventually becomes unlocked again.
O4 == [](V1 = locked => <>(V1 = unlocked))

=================================================================================
