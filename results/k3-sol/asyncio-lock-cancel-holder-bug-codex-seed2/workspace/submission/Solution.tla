------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V3, V1, V2

O1 == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

O2 ==
    /\ V3 \in Seq(Tasks)
    /\ V1 \in LockStates
    /\ V2 \in [Tasks -> TaskStates]

Init ==
    /\ V3 = <<>>
    /\ V1 = unlocked
    /\ V2 = [task \in Tasks |-> running]

HasWakeup == \E task \in Tasks : V2[task] = wakeup

CanAcquireImmediately ==
    /\ ~HasWakeup
    /\ V3 = <<>>
    /\ V1 = unlocked

A1(task) ==
    /\ V2[task] = running
    /\ IF CanAcquireImmediately
          THEN /\ V3' = V3
               /\ V1' = locked
               /\ V2' = [V2 EXCEPT ![task] = acquired]
          ELSE /\ V3' = Append(V3, task)
               /\ V1' = V1
               /\ V2' = [V2 EXCEPT ![task] = waiting]

EligibleIndices ==
    {index \in 1..Len(V3) : V2[V3[index]] # canceled}

FirstEligibleIndex ==
    CHOOSE index \in EligibleIndices :
        \A otherIndex \in EligibleIndices : index <= otherIndex

StateAfterRelease(task) ==
    LET holderDone == [V2 EXCEPT ![task] = done]
    IN  IF EligibleIndices = {}
           THEN holderDone
           ELSE [holderDone EXCEPT
                    ![V3[FirstEligibleIndex]] = wakeup]

A4(task) ==
    /\ V2[task] = acquired
    /\ V3' = V3
    /\ V1' = unlocked
    /\ V2' = StateAfterRelease(task)

A5(task) ==
    /\ V2[task] = wakeup
    /\ V3' = SelectSeq(V3, LAMBDA queuedTask : queuedTask # task)
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]

A2(task) ==
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

AllFinished ==
    \A task \in Tasks : V2[task] \in {done, canceled}

A3 ==
    /\ AllFinished
    /\ UNCHANGED O1

Next ==
    \/ \E task \in Tasks : A1(task)
    \/ \E task \in Tasks : A4(task)
    \/ \E task \in Tasks : A5(task)
    \/ \E task \in Tasks : A2(task)
    \/ A3

O3 ==
    \A firstTask \in Tasks :
        \A secondTask \in Tasks :
            /\ V2[firstTask] = acquired
            /\ V2[secondTask] = acquired
            => firstTask = secondTask

O4 == <>AllFinished

O5 == (V1 = locked) ~> (V1 = unlocked)

Spec ==
    /\ Init
    /\ [][Next]_O1
    /\ \A task \in Tasks :
          /\ WF_O1(A1(task))
          /\ WF_O1(A4(task))
          /\ WF_O1(A5(task))

=============================================================================
