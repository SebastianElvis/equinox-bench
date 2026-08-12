---------------------------- MODULE Buggy ----------------------------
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

Init ==
  /\ V1 = unlocked
  /\ V2 = [t \in Tasks |-> running]
  /\ V3 = << >>

CanAcquireNow ==
  /\ V1 = unlocked
  /\ \A s \in Tasks : V2[s] # wakeup
  /\ V3 = << >>

Acquire(t) ==
  /\ V2[t] = running
  /\ IF CanAcquireNow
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

Wakeup(t) ==
  /\ V2[t] = wakeup
  /\ V1' = locked
  /\ V2' = [V2 EXCEPT ![t] = acquired]
  /\ V3' = RemoveTask(V3, t)

AllTerminated == \A t \in Tasks : V2[t] \in {done, canceled}

Terminate ==
  /\ AllTerminated
  /\ UNCHANGED vars

TaskStep(t) == Acquire(t) \/ Cancel(t) \/ Release(t) \/ Wakeup(t)

Next == \E t \in Tasks : TaskStep(t) \/ Terminate

Spec == Init /\ [][Next]_vars
           /\ \A t \in Tasks : WF_vars(Acquire(t)) /\ WF_vars(Release(t))
                                                     /\ WF_vars(Wakeup(t))

TypeOK ==
  /\ V1 \in LockStates
  /\ V2 \in [Tasks -> TaskStates]
  /\ V3 \in Seq(Tasks)

MutualExclusion ==
  Cardinality({t \in Tasks : V2[t] = acquired}) <= 1

LockProgress == [](V1 = locked => <>(V1 = unlocked))

Termination == <>(\A t \in Tasks : V2[t] \in {done, canceled})

=============================================================================
