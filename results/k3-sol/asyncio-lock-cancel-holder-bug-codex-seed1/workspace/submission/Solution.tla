------------------------------ MODULE Solution ------------------------------
EXTENDS Sequences

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V3, V1, V2

O1 == <<V3, V1, V2>>

O2 ==
    /\ V3 \in Seq(Tasks)
    /\ V1 \in {locked, unlocked}
    /\ V2 \in [Tasks -> {running, acquired, waiting, wakeup, canceled, done}]

O3 ==
    \A first \in Tasks :
        \A second \in Tasks :
            (V2[first] = acquired /\ V2[second] = acquired) => first = second

O4 == <> (\A task \in Tasks : V2[task] \in {done, canceled})

O5 == (V1 = locked) ~> (V1 = unlocked)

Init ==
    /\ V3 = <<>>
    /\ V1 = unlocked
    /\ V2 = [task \in Tasks |-> running]

A1(task) ==
    /\ V2[task] = running
    /\ IF /\ V1 = unlocked
          /\ V3 = <<>>
          /\ ~(\E other \in Tasks : V2[other] = wakeup)
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ UNCHANGED V3
       ELSE /\ V3' = Append(V3, task)
            /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ UNCHANGED V1

A4(task) ==
    /\ V2[task] = acquired
    /\ LET eligibleWaiters ==
               SelectSeq(V3, LAMBDA waiter : V2[waiter] /= canceled)
       IN /\ V1' = unlocked
          /\ V2' =
                 IF Len(eligibleWaiters) = 0
                 THEN [V2 EXCEPT ![task] = done]
                 ELSE [V2 EXCEPT
                           ![task] = done,
                           ![Head(eligibleWaiters)] = wakeup]
          /\ UNCHANGED V3

A5(task) ==
    /\ V2[task] = wakeup
    /\ V3' = SelectSeq(V3, LAMBDA waiter : waiter /= task)
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]

A2(task) ==
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

A3 ==
    /\ \A task \in Tasks : V2[task] \in {done, canceled}
    /\ UNCHANGED O1

Next ==
    \/ (\E task \in Tasks : A1(task))
    \/ (\E task \in Tasks : A4(task))
    \/ (\E task \in Tasks : A5(task))
    \/ (\E task \in Tasks : A2(task))
    \/ A3

Spec ==
    /\ Init
    /\ [][Next]_O1
    /\ \A task \in Tasks :
           /\ WF_O1(A1(task))
           /\ WF_O1(A4(task))
           /\ WF_O1(A5(task))

=============================================================================
