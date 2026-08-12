------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V3, V1, V2

vars == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

Init ==
    /\ V3 = <<>>
    /\ V1 = unlocked
    /\ V2 = [task \in Tasks |-> running]

O1 ==
    /\ V3 \in Seq(Tasks)
    /\ V1 \in LockStates
    /\ V2 \in [Tasks -> TaskStates]

O2 == Cardinality({task \in Tasks : V2[task] = acquired}) <= 1

O3(f) == {f[index] : index \in DOMAIN f}

A1(task) ==
    /\ task \in Tasks
    /\ V2[task] = running
    /\ IF /\ V1 = unlocked
          /\ wakeup \notin O3(V2)
          /\ \A waiter \in O3(V3) : V2[waiter] = canceled
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ UNCHANGED V3
       ELSE /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ V3' = Append(V3, task)
            /\ UNCHANGED V1

Cancel(task) ==
    /\ task \in Tasks
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

HasLiveWaiter == \E index \in 1..Len(V3) : V2[V3[index]] # canceled

FirstLiveWaiterIndex ==
    CHOOSE index \in 1..Len(V3) :
        /\ V2[V3[index]] # canceled
        /\ \A prior \in 1..(index - 1) : V2[V3[prior]] = canceled

Release(task) ==
    /\ task \in Tasks
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ V3' = V3
    /\ IF HasLiveWaiter
          THEN V2' = [V2 EXCEPT
                         ![task] = done,
                         ![V3[FirstLiveWaiterIndex]] = wakeup]
          ELSE V2' = [V2 EXCEPT ![task] = done]

RemoveAt(sequence, index) ==
    SubSeq(sequence, 1, index - 1) \o
        SubSeq(sequence, index + 1, Len(sequence))

Wakeup(task) ==
    /\ task \in Tasks
    /\ V2[task] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = RemoveAt(V3,
                       CHOOSE index \in 1..Len(V3) : V3[index] = task)

Terminated ==
    /\ \A task \in Tasks : V2[task] \in {done, canceled}
    /\ UNCHANGED vars

Next ==
    \/ \E task \in Tasks :
          A1(task) \/ Cancel(task) \/ Release(task) \/ Wakeup(task)
    \/ Terminated

O4 == (V1 = locked) ~> (V1 = unlocked)

O5 == <> (\A task \in Tasks : V2[task] \in {done, canceled})

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A task \in Tasks :
          /\ WF_vars(A1(task))
          /\ WF_vars(Release(task))
          /\ WF_vars(Wakeup(task))

=============================================================================
