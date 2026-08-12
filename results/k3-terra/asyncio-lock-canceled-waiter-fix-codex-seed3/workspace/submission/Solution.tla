------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V3, V1, V2

vars == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}

Init ==
    /\ V3 = <<>>
    /\ V1 = unlocked
    /\ V2 = [task \in Tasks |-> running]

O1 ==
    /\ V3 \in Seq(Tasks)
    /\ V1 \in {locked, unlocked}
    /\ V2 \in [Tasks -> TaskStates]

O2 == Cardinality({task \in Tasks : V2[task] = acquired}) <= 1

O3(f) == \A i \in DOMAIN f : V2[f[i]] = canceled

NoWakeup == \A task \in Tasks : V2[task] # wakeup

HasNonCanceledWaiter ==
    \E i \in DOMAIN V3 : V2[V3[i]] # canceled

FirstNonCanceledIndex ==
    CHOOSE i \in DOMAIN V3 :
        /\ V2[V3[i]] # canceled
        /\ \A j \in DOMAIN V3 : j < i => V2[V3[j]] = canceled

A1(task) ==
    /\ V2[task] = running
    /\ IF /\ NoWakeup
          /\ V1 = unlocked
          /\ O3(V3)
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ UNCHANGED V3
       ELSE /\ UNCHANGED V1
            /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ V3' = Append(V3, task)

Cancel(task) ==
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

Release(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ V2' =
        IF HasNonCanceledWaiter
        THEN [V2 EXCEPT
                ![task] = done,
                ![V3[FirstNonCanceledIndex]] = wakeup]
        ELSE [V2 EXCEPT ![task] = done]
    /\ UNCHANGED V3

Wakeup(task) ==
    /\ V2[task] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = SelectSeq(V3, LAMBDA entry : entry # task)

AllFinished == \A task \in Tasks : V2[task] \in {done, canceled}

Terminate ==
    /\ AllFinished
    /\ UNCHANGED vars

Next ==
    \/ \E task \in Tasks : A1(task)
    \/ \E task \in Tasks : Cancel(task)
    \/ \E task \in Tasks : Release(task)
    \/ \E task \in Tasks : Wakeup(task)
    \/ Terminate

O4 == (V1 = locked) ~> (V1 = unlocked)

O5 == \A task \in Tasks : <>(V2[task] \in {done, canceled})

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A task \in Tasks :
         /\ WF_vars(A1(task))
         /\ WF_vars(Release(task))
         /\ WF_vars(Wakeup(task))

=============================================================================
