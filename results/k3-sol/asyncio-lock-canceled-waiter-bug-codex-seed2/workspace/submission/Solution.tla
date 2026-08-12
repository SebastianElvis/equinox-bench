------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, Sequences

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

HasWakeup == \E task \in Tasks : V2[task] = wakeup

CanAcquireNow ==
    /\ V1 = unlocked
    /\ V3 = <<>>
    /\ ~HasWakeup

Acquire(task) ==
    /\ V2[task] = running
    /\ IF CanAcquireNow
          THEN /\ V1' = locked
               /\ V2' = [V2 EXCEPT ![task] = acquired]
               /\ UNCHANGED V3
          ELSE /\ V2' = [V2 EXCEPT ![task] = waiting]
               /\ V3' = Append(V3, task)
               /\ UNCHANGED V1

NonCanceledWaiterIndices ==
    {index \in 1..Len(V3) : V2[V3[index]] # canceled}

HasNonCanceledWaiter == NonCanceledWaiterIndices # {}

FirstNonCanceledWaiter ==
    V3[CHOOSE index \in NonCanceledWaiterIndices :
        \A other \in NonCanceledWaiterIndices : index <= other]

Release(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ V2' = IF HasNonCanceledWaiter
                 THEN [V2 EXCEPT
                          ![task] = done,
                          ![FirstNonCanceledWaiter] = wakeup]
                 ELSE [V2 EXCEPT ![task] = done]
    /\ UNCHANGED V3

Wakeup(task) ==
    /\ V2[task] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = SelectSeq(V3, LAMBDA waiterTask : waiterTask # task)

\* A canceled waiter stays in the waiter sequence.
A1(task) ==
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

Terminate ==
    /\ \A task \in Tasks : V2[task] \in {done, canceled}
    /\ UNCHANGED vars

Next ==
    \/ \E task \in Tasks :
          \/ Acquire(task)
          \/ Release(task)
          \/ Wakeup(task)
          \/ A1(task)
    \/ Terminate

Fairness ==
    \A task \in Tasks :
        /\ WF_vars(Acquire(task))
        /\ WF_vars(Release(task))
        /\ WF_vars(Wakeup(task))

Spec == Init /\ [][Next]_vars /\ Fairness

O3 == <> (\A task \in Tasks : V2[task] \in {done, canceled})

O4 == (V1 = locked) ~> (V1 = unlocked)

=============================================================================
