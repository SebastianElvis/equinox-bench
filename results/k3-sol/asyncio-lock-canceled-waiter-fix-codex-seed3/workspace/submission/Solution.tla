------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences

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

O2 ==
    \A first, second \in Tasks :
        /\ V2[first] = acquired
        /\ V2[second] = acquired
        => first = second

O3(f) == {f[index] : index \in DOMAIN f}

A1(task) ==
    /\ task \in Tasks
    /\ V2[task] = running
    /\ IF /\ V1 = unlocked
           /\ ~(\E other \in Tasks : V2[other] = wakeup)
           /\ \A waiter \in O3(V3) : V2[waiter] = canceled
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ UNCHANGED V3
       ELSE /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ V3' = Append(V3, task)
            /\ UNCHANGED V1

LOCAL Cancel(task) ==
    /\ task \in Tasks
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

LOCAL FirstNonCanceledIndex ==
    CHOOSE index \in DOMAIN V3 :
        /\ V2[V3[index]] # canceled
        /\ \A earlier \in 1..(index - 1) :
               V2[V3[earlier]] = canceled

LOCAL Release(task) ==
    /\ task \in Tasks
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ V3' = V3
    /\ IF \A waiter \in O3(V3) : V2[waiter] = canceled
       THEN V2' = [V2 EXCEPT ![task] = done]
       ELSE V2' = [V2 EXCEPT
                       ![task] = done,
                       ![V3[FirstNonCanceledIndex]] = wakeup]

LOCAL RemoveAt(sequence, removeIndex) ==
    [index \in 1..(Len(sequence) - 1) |->
        IF index < removeIndex
        THEN sequence[index]
        ELSE sequence[index + 1]]

LOCAL CompleteWakeup(task) ==
    /\ task \in Tasks
    /\ V2[task] = wakeup
    /\ LET waiterIndex ==
               CHOOSE index \in DOMAIN V3 : V3[index] = task
       IN /\ V1' = locked
          /\ V2' = [V2 EXCEPT ![task] = acquired]
          /\ V3' = RemoveAt(V3, waiterIndex)

LOCAL TerminationStutter ==
    /\ \A task \in Tasks : V2[task] \in {done, canceled}
    /\ UNCHANGED vars

Next ==
    \/ \E task \in Tasks : A1(task)
    \/ \E task \in Tasks : Cancel(task)
    \/ \E task \in Tasks : Release(task)
    \/ \E task \in Tasks : CompleteWakeup(task)
    \/ TerminationStutter

O4 == (V1 = locked) ~> (V1 = unlocked)

O5 == <> (\A task \in Tasks : V2[task] \in {done, canceled})

Fairness ==
    \A task \in Tasks :
        /\ WF_vars(A1(task))
        /\ WF_vars(Release(task))
        /\ WF_vars(CompleteWakeup(task))

Spec == Init /\ [][Next]_vars /\ Fairness

=============================================================================
