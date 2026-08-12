---------------------------- MODULE Solution ----------------------------
(***************************************************************************)
(* Historical Python asyncio lock, after the canceled-waiter fix.          *)
(*                                                                          *)
(* A cancelled waiter stays in the waiter sequence V3 but no longer blocks *)
(* immediate acquisition of an otherwise free lock: immediate acquisition  *)
(* is admissible whenever every task named in V3 is canceled, not only     *)
(* when V3 is empty.                                                       *)
(***************************************************************************)
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

Range(seq) == {seq[i] : i \in 1..Len(seq)}

RemoveTask(seq, t) == SelectSeq(seq, LAMBDA s : s # t)

(* -------------------------------------------------------------------- *)
(* Init                                                                  *)
(* -------------------------------------------------------------------- *)

Init ==
  /\ V1 = unlocked
  /\ V2 = [t \in Tasks |-> running]
  /\ V3 = << >>

(* -------------------------------------------------------------------- *)
(* Fixed acquisition: a running task acquires immediately when the lock *)
(* is free, no task is currently woken, and every waiter is canceled;   *)
(* otherwise it joins the waiter sequence.                              *)
(* -------------------------------------------------------------------- *)

CanAcquireNow ==
  /\ V1 = unlocked
  /\ \A s \in Tasks : V2[s] # wakeup
  /\ \A s \in Range(V3) : V2[s] = canceled

Acquire(t) ==
  /\ V2[t] = running
  /\ IF CanAcquireNow
     THEN /\ V1' = locked
          /\ V2' = [V2 EXCEPT ![t] = acquired]
          /\ V3' = V3
     ELSE /\ V1' = V1
          /\ V2' = [V2 EXCEPT ![t] = waiting]
          /\ V3' = Append(V3, t)

(* -------------------------------------------------------------------- *)
(* Cancellation: only waiting tasks may be canceled; the waiter entry   *)
(* stays in V3.                                                         *)
(* -------------------------------------------------------------------- *)

Cancel(t) ==
  /\ V2[t] = waiting
  /\ V2' = [V2 EXCEPT ![t] = canceled]
  /\ V1' = V1
  /\ V3' = V3

(* -------------------------------------------------------------------- *)
(* Release: the holder unlocks, completes, and marks the first          *)
(* noncanceled waiter (if any) for wakeup, without touching V3.         *)
(* -------------------------------------------------------------------- *)

WaitingIndices == {i \in 1..Len(V3) : V2[V3[i]] = waiting}

FirstWaitingIndex == CHOOSE i \in WaitingIndices :
                        \A j \in WaitingIndices : i <= j

Release(t) ==
  /\ V2[t] = acquired
  /\ V1' = unlocked
  /\ V3' = V3
  /\ IF WaitingIndices = {}
     THEN V2' = [V2 EXCEPT ![t] = done]
     ELSE V2' = [V2 EXCEPT ![t] = done, ![V3[FirstWaitingIndex]] = wakeup]

(* -------------------------------------------------------------------- *)
(* Wakeup completion: a woken task acquires the lock and removes itself *)
(* from V3.                                                             *)
(* -------------------------------------------------------------------- *)

Wakeup(t) ==
  /\ V2[t] = wakeup
  /\ V1' = locked
  /\ V2' = [V2 EXCEPT ![t] = acquired]
  /\ V3' = RemoveTask(V3, t)

(* -------------------------------------------------------------------- *)
(* Termination stutter, enabled once every task is done or canceled.    *)
(* -------------------------------------------------------------------- *)

AllTerminated == \A t \in Tasks : V2[t] \in {done, canceled}

Terminate ==
  /\ AllTerminated
  /\ UNCHANGED vars

(* -------------------------------------------------------------------- *)
(* Next-state relation and specification                                 *)
(* -------------------------------------------------------------------- *)

TaskStep(t) == Acquire(t) \/ Cancel(t) \/ Release(t) \/ Wakeup(t)

Next == \E t \in Tasks : TaskStep(t) \/ Terminate

Spec == Init /\ [][Next]_vars
           /\ \A t \in Tasks : WF_vars(Acquire(t)) /\ WF_vars(Release(t))
                                                     /\ WF_vars(Wakeup(t))

(* -------------------------------------------------------------------- *)
(* Properties                                                            *)
(* -------------------------------------------------------------------- *)

TypeOK ==
  /\ V1 \in LockStates
  /\ V2 \in [Tasks -> TaskStates]
  /\ V3 \in Seq(Tasks)

MutualExclusion ==
  Cardinality({t \in Tasks : V2[t] = acquired}) <= 1

LockProgress == [](V1 = locked => <>(V1 = unlocked))

Termination == <>(\A t \in Tasks : V2[t] \in {done, canceled})

=============================================================================
