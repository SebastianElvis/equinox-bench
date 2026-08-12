------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V3, V1, V2

vars == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

O1 == V1 \in LockStates

O2 == V2 \in [Tasks -> TaskStates]

O3 == V3 \in Seq(Tasks)

O4 ==
    \A first \in Tasks :
        \A second \in Tasks :
            (V2[first] = acquired /\ V2[second] = acquired)
                => first = second

AllTasksFinished ==
    \A task \in Tasks : V2[task] \in {done, canceled}

O5 == <>AllTasksFinished

Init ==
    /\ V3 = <<>>
    /\ V1 = unlocked
    /\ V2 = [task \in Tasks |-> running]

CanAcquireImmediately ==
    /\ V1 = unlocked
    /\ V3 = <<>>
    /\ \A task \in Tasks : V2[task] /= wakeup

EligibleWaiterIndices ==
    {index \in 1..Len(V3) : V2[V3[index]] /= canceled}

HasEligibleWaiter == EligibleWaiterIndices /= {}

FirstEligibleWaiterIndex ==
    CHOOSE index \in EligibleWaiterIndices :
        \A other \in EligibleWaiterIndices : index <= other

FirstEligibleWaiter == V3[FirstEligibleWaiterIndex]

A1(task) ==
    /\ task \in Tasks
    /\ V2[task] = running
    /\ V1' = IF CanAcquireImmediately THEN locked ELSE V1
    /\ V2' = [V2 EXCEPT
                  ![task] = IF CanAcquireImmediately
                             THEN acquired
                             ELSE waiting]
    /\ V3' = IF CanAcquireImmediately
              THEN V3
              ELSE Append(V3, task)

A4(task) ==
    /\ task \in Tasks
    /\ V2[task] = acquired
    /\ V3' = V3
    /\ V1' = unlocked
    /\ V2' = IF HasEligibleWaiter
              THEN [V2 EXCEPT
                        ![task] = done,
                        ![FirstEligibleWaiter] = wakeup]
              ELSE [V2 EXCEPT ![task] = done]

A5(task) ==
    /\ task \in Tasks
    /\ V2[task] = wakeup
    /\ V3' = SelectSeq(V3, LAMBDA waiter : waiter /= task)
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]

A2(task) ==
    /\ task \in Tasks
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

A3 ==
    /\ AllTasksFinished
    /\ UNCHANGED vars

Next ==
    \/ \E task \in Tasks :
        A1(task) \/ A4(task) \/ A5(task) \/ A2(task)
    \/ A3

Fairness ==
    \A task \in Tasks :
        /\ WF_vars(A1(task))
        /\ WF_vars(A4(task))
        /\ WF_vars(A5(task))

Spec == Init /\ [][Next]_vars /\ Fairness

=============================================================================
