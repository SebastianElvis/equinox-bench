---------------------------- MODULE Solution ----------------------------
(* Historical Python asyncio.Lock, after the canceled-waiter fix.        *)
(* Cancellation stays restricted to waiting tasks and canceled entries   *)
(* remain in the waiter sequence, but a sequence whose entire range is   *)
(* canceled no longer blocks immediate acquisition.                     *)

EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

Range(seq) == {seq[i] : i \in DOMAIN seq}

----------------------------------------------------------------------------
TypeOK ==
  /\ V1 \in LockStates
  /\ V2 \in [Tasks -> TaskStates]
  /\ V3 \in Seq(Tasks)

----------------------------------------------------------------------------
Init ==
  /\ V1 = unlocked
  /\ V2 = [t \in Tasks |-> running]
  /\ V3 = <<>>

----------------------------------------------------------------------------
(* Fixed acquisition: a running task acquires immediately when the lock  *)
(* is free, no task is currently marked for wakeup, and every task named *)
(* in the waiter sequence is canceled (vacuously true when the sequence  *)
(* is empty). Otherwise the task becomes waiting and is appended.        *)
Acquire(t) ==
  /\ V2[t] = running
  /\ IF /\ V1 = unlocked
        /\ \A s \in Tasks : V2[s] # wakeup
        /\ \A s \in Range(V3) : V2[s] = canceled
     THEN /\ V1' = locked
          /\ V2' = [V2 EXCEPT ![t] = acquired]
          /\ V3' = V3
     ELSE /\ V1' = V1
          /\ V2' = [V2 EXCEPT ![t] = waiting]
          /\ V3' = Append(V3, t)

(* Cancellation is restricted to waiting tasks; the waiter entry stays.  *)
Cancel(t) ==
  /\ V2[t] = waiting
  /\ V2' = [V2 EXCEPT ![t] = canceled]
  /\ V1' = V1
  /\ V3' = V3

(* Release unlocks and completes the holder, marking the first          *)
(* noncanceled waiter (if any) for wakeup without changing the sequence.*)
Release(t) ==
  /\ V2[t] = acquired
  /\ V1' = unlocked
  /\ LET candidates == {i \in DOMAIN V3 : V2[V3[i]] = waiting}
     IN IF candidates = {}
        THEN V2' = [V2 EXCEPT ![t] = done]
        ELSE LET idx == CHOOSE i \in candidates : \A j \in candidates : i <= j
             IN V2' = [V2 EXCEPT ![t] = done, ![V3[idx]] = wakeup]
  /\ V3' = V3

(* A woken task acquires, locks the lock, and removes itself from V3.   *)
Wakeup(t) ==
  /\ V2[t] = wakeup
  /\ V1' = locked
  /\ V2' = [V2 EXCEPT ![t] = acquired]
  /\ V3' = SelectSeq(V3, LAMBDA x : x # t)

(* Termination stutter, enabled once every task is done or canceled.    *)
TerminationStutter ==
  /\ \A t \in Tasks : V2[t] \in {done, canceled}
  /\ UNCHANGED vars

----------------------------------------------------------------------------
Next ==
  \/ \E t \in Tasks : Acquire(t) \/ Cancel(t) \/ Release(t) \/ Wakeup(t)
  \/ TerminationStutter

Spec ==
  /\ Init
  /\ [][Next]_vars
  /\ \A t \in Tasks : WF_vars(Acquire(t))
  /\ \A t \in Tasks : WF_vars(Release(t))
  /\ \A t \in Tasks : WF_vars(Wakeup(t))

----------------------------------------------------------------------------
Mutex == Cardinality({t \in Tasks : V2[t] = acquired}) <= 1

LockProgress == [](V1 = locked => <>(V1 = unlocked))

Termination == <>(\A t \in Tasks : V2[t] \in {done, canceled})

============================================================================
