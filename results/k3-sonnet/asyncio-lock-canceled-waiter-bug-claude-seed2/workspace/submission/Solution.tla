---------------------------- MODULE Solution ----------------------------
(* Historical asyncio-lock variant: cancellation is restricted to waiting  *)
(* tasks, and a canceled waiter's entry is retained in the FIFO sequence,  *)
(* reproducing the documented stale-waiter deadlock.                      *)

EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS
    Tasks,
    running, acquired, waiting, wakeup, canceled, done,
    locked, unlocked

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

TypeOK ==
    /\ V1 \in LockStates
    /\ V2 \in [Tasks -> TaskStates]
    /\ V3 \in Seq(Tasks)

----------------------------------------------------------------------------
(* Initial states *)

Init ==
    /\ V1 = unlocked
    /\ V2 = [t \in Tasks |-> running]
    /\ V3 = <<>>

----------------------------------------------------------------------------
(* Sub-actions of A1 *)

\* O1: cancellation - only a waiting task can be canceled; its entry in the
\* ordered sequence is intentionally retained (the historical defect).
O1(t) ==
    /\ V2[t] = waiting
    /\ V2' = [V2 EXCEPT ![t] = canceled]
    /\ UNCHANGED <<V1, V3>>

\* O2: historical acquisition attempt by a running task. It acquires
\* immediately only when no task is marked for wakeup, the waiter sequence
\* is empty, and the lock is unlocked; otherwise it becomes waiting and is
\* appended to the sequence, even if the sequence holds only canceled
\* entries.
O2(t) ==
    /\ V2[t] = running
    /\ IF /\ ~ \E s \in Tasks : V2[s] = wakeup
          /\ V3 = <<>>
          /\ V1 = unlocked
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![t] = acquired]
            /\ UNCHANGED V3
       ELSE /\ V2' = [V2 EXCEPT ![t] = waiting]
            /\ V3' = Append(V3, t)
            /\ UNCHANGED V1

\* O3: release - unlocks the lock, completes the holder, and marks the
\* first noncanceled (i.e. still-waiting) entry of the sequence for wakeup
\* when one exists. Waiter entries are never removed here.
O3(t) ==
    /\ V2[t] = acquired
    /\ V1 = locked
    /\ V1' = unlocked
    /\ LET idxSet == {i \in 1..Len(V3) : V2[V3[i]] = waiting}
       IN IF idxSet = {}
          THEN V2' = [V2 EXCEPT ![t] = done]
          ELSE LET idx == CHOOSE i \in idxSet : \A j \in idxSet : i <= j
                   w   == V3[idx]
               IN V2' = [[V2 EXCEPT ![t] = done] EXCEPT ![w] = wakeup]
    /\ UNCHANGED V3

\* O4: wakeup completion - the woken task acquires the lock and removes its
\* own entry from the waiter sequence.
O4(t) ==
    /\ V2[t] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![t] = acquired]
    /\ V3' = SelectSeq(V3, LAMBDA x : x # t)

----------------------------------------------------------------------------
(* Per-task dispatcher and full next-state relation *)

A1(t) == O1(t) \/ O2(t) \/ O3(t) \/ O4(t)

AllTerminal == \A t \in Tasks : V2[t] \in {done, canceled}

Next ==
    \/ \E t \in Tasks : A1(t)
    \/ AllTerminal /\ UNCHANGED vars

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A t \in Tasks : WF_vars(O2(t)) /\ WF_vars(O3(t)) /\ WF_vars(O4(t))

----------------------------------------------------------------------------
(* Properties *)

MutualExclusion == Cardinality({t \in Tasks : V2[t] = acquired}) <= 1

Termination == <> AllTerminal

LockProgress == [](V1 = locked => <>(V1 = unlocked))

============================================================================
