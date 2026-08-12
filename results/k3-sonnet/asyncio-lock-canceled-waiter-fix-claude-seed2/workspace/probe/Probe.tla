---------------------------- MODULE Probe ----------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V1, V2, V3

vars == <<V1, V2, V3>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

Range(seq) == {seq[i] : i \in DOMAIN seq}

Init ==
  /\ V1 = unlocked
  /\ V2 = [t \in Tasks |-> running]
  /\ V3 = <<>>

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

Cancel(t) ==
  /\ V2[t] = waiting
  /\ V2' = [V2 EXCEPT ![t] = canceled]
  /\ V1' = V1
  /\ V3' = V3

Release(t) ==
  /\ V2[t] = acquired
  /\ V1' = unlocked
  /\ LET candidates == {i \in DOMAIN V3 : V2[V3[i]] = waiting}
     IN IF candidates = {}
        THEN V2' = [V2 EXCEPT ![t] = done]
        ELSE LET idx == CHOOSE i \in candidates : \A j \in candidates : i <= j
             IN V2' = [V2 EXCEPT ![t] = done, ![V3[idx]] = wakeup]
  /\ V3' = V3

Wakeup(t) ==
  /\ V2[t] = wakeup
  /\ V1' = locked
  /\ V2' = [V2 EXCEPT ![t] = acquired]
  /\ V3' = SelectSeq(V3, LAMBDA x : x # t)

TerminationStutter ==
  /\ \A t \in Tasks : V2[t] \in {done, canceled}
  /\ UNCHANGED vars

Next ==
  \/ \E t \in Tasks : Acquire(t) \/ Cancel(t) \/ Release(t) \/ Wakeup(t)
  \/ TerminationStutter

Spec ==
  /\ Init
  /\ [][Next]_vars
  /\ \A t \in Tasks : WF_vars(Acquire(t))
  /\ \A t \in Tasks : WF_vars(Release(t))
  /\ \A t \in Tasks : WF_vars(Wakeup(t))

(* Sanity probes: these are expected to be VIOLATED, proving reachability *)
(* of the "fixed" behavior (immediate acquire despite a nonempty, fully  *)
(* canceled waiter sequence) and of ordinary waiting/cancel/wakeup paths.*)
NeverAllCanceledGuardEnabled ==
  ~ (/\ Len(V3) > 0
     /\ V1 = unlocked
     /\ \A s \in Range(V3) : V2[s] = canceled
     /\ \E t \in Tasks : V2[t] = running)

NeverCancel == ~ (\E t \in Tasks : V2[t] = canceled)

NeverWakeupState == ~ (\E t \in Tasks : V2[t] = wakeup)

============================================================================
