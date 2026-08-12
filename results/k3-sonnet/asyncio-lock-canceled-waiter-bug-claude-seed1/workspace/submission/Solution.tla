---------------------------- MODULE Solution ----------------------------
(* Historical asyncio-style lock: cancellation is restricted to waiting   *)
(* tasks, and a canceled waiter's entry in the ordered waiter sequence is *)
(* never removed. This reproduces the documented stale-waiter deadlock:   *)
(* once any waiter has been canceled, the waiter sequence never becomes   *)
(* empty again, so later runnable tasks always take the "become waiting"  *)
(* branch even while the lock is unlocked and nobody actually holds it.   *)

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

------------------------------------------------------------------------
(* Helper: indices of V3 whose task is still (actively) waiting.         *)
WaitingIdx == {i \in 1..Len(V3) : V2[V3[i]] = waiting}

Min(S) == CHOOSE x \in S : \A y \in S : x <= y

NoTaskWokenUp == ~ \E s \in Tasks : V2[s] = wakeup

------------------------------------------------------------------------
Init ==
    /\ V1 = unlocked
    /\ V2 = [t \in Tasks |-> running]
    /\ V3 = <<>>

(* A running task acquires immediately only when the lock is free, no    *)
(* task is currently marked for wakeup, and the waiter sequence is       *)
(* empty. Otherwise it becomes waiting and is appended to the sequence,  *)
(* even if every entry already present is stale (canceled).              *)
TryAcquire(t) ==
    /\ V2[t] = running
    /\ IF /\ V1 = unlocked
          /\ V3 = <<>>
          /\ NoTaskWokenUp
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![t] = acquired]
            /\ V3' = V3
       ELSE /\ V1' = V1
            /\ V2' = [V2 EXCEPT ![t] = waiting]
            /\ V3' = Append(V3, t)

(* Only a waiting task may be canceled. Its sequence entry is retained.  *)
Cancel(t) ==
    /\ V2[t] = waiting
    /\ V2' = [V2 EXCEPT ![t] = canceled]
    /\ UNCHANGED <<V1, V3>>

(* Release unlocks and completes the holder. It marks the first          *)
(* noncanceled waiter (if any) for wakeup, but never removes waiter      *)
(* entries from the sequence.                                            *)
Release(t) ==
    /\ V2[t] = acquired
    /\ V1' = unlocked
    /\ V2' = IF WaitingIdx = {}
              THEN [V2 EXCEPT ![t] = done]
              ELSE [V2 EXCEPT ![t] = done, ![V3[Min(WaitingIdx)]] = wakeup]
    /\ V3' = V3

(* The woken task acquires the lock and removes its (unique) sequence    *)
(* entry.                                                                 *)
WakeupComplete(t) ==
    /\ V2[t] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![t] = acquired]
    /\ V3' = SelectSeq(V3, LAMBDA x : x # t)

(* Stutter action, enabled once every task has terminated (done or       *)
(* canceled), so Next stays enabled at terminal states.                  *)
TerminationStutter ==
    /\ \A t \in Tasks : V2[t] \in {done, canceled}
    /\ UNCHANGED vars

Next ==
    \/ \E t \in Tasks : Cancel(t) \/ TryAcquire(t) \/ Release(t) \/ WakeupComplete(t)
    \/ TerminationStutter

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A t \in Tasks : /\ WF_vars(TryAcquire(t))
                         /\ WF_vars(Release(t))
                         /\ WF_vars(WakeupComplete(t))

------------------------------------------------------------------------
(* Properties used for local validation. *)

MutualExclusion == Cardinality({t \in Tasks : V2[t] = acquired}) <= 1

Termination == \A t \in Tasks : <>(V2[t] \in {done, canceled})

LockProgress == [](V1 = locked => <>(V1 = unlocked))

============================================================================
