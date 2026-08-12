------------------------------ MODULE Solution ------------------------------
EXTENDS Sequences, FiniteSets

CONSTANTS Tasks, running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V3, V1, V2

vars == <<V3, V1, V2>>

Init ==
    /\ V3 = <<>>
    /\ V1 = unlocked
    /\ V2 = [task \in Tasks |-> running]

O1 ==
    /\ V3 \in Seq(Tasks)
    /\ V1 \in {locked, unlocked}
    /\ V2 \in [Tasks -> {running, acquired, waiting, wakeup, canceled, done}]

O2 ==
    Cardinality({task \in Tasks : V2[task] = acquired}) <= 1

O3(f) == SelectSeq(V3, LAMBDA task : task # f)

A1(task) ==
    /\ V2[task] = running
    /\ IF /\ V1 = unlocked
          /\ \A other \in Tasks : V2[other] # wakeup
          /\ \A waiter \in {V3[index] : index \in 1..Len(V3)} :
                V2[waiter] = canceled
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ UNCHANGED V3
       ELSE /\ UNCHANGED V1
            /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ V3' = Append(V3, task)

Release(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ IF Len(SelectSeq(V3, LAMBDA waiter : V2[waiter] # canceled)) = 0
       THEN V2' = [V2 EXCEPT ![task] = done]
       ELSE V2' =
              [V2 EXCEPT ![task] = done,
                         ![Head(SelectSeq(V3,
                                            LAMBDA waiter :
                                                V2[waiter] # canceled))] = wakeup]
    /\ UNCHANGED V3

Wakeup(task) ==
    /\ V2[task] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = O3(task)

Cancel(task) ==
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

Terminate ==
    /\ \A task \in Tasks : V2[task] \in {done, canceled}
    /\ UNCHANGED vars

Next ==
    \/ \E task \in Tasks : A1(task)
    \/ \E task \in Tasks : Release(task)
    \/ \E task \in Tasks : Wakeup(task)
    \/ \E task \in Tasks : Cancel(task)
    \/ Terminate

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A task \in Tasks :
          /\ WF_vars(A1(task))
          /\ WF_vars(Release(task))
          /\ WF_vars(Wakeup(task))

O4 == [](V1 = locked => <>(V1 = unlocked))

O5 == \A task \in Tasks : <>(V2[task] \in {done, canceled})

=============================================================================
