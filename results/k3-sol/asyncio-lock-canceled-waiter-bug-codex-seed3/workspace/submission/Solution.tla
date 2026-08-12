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

NoTaskIsWaking ==
    \A task \in Tasks : V2[task] # wakeup

CanAcquireNow ==
    /\ NoTaskIsWaking
    /\ V3 = <<>>
    /\ V1 = unlocked

Acquire(task) ==
    /\ V2[task] = running
    /\ IF CanAcquireNow
          THEN /\ V3' = V3
               /\ V1' = locked
               /\ V2' = [V2 EXCEPT ![task] = acquired]
          ELSE /\ V3' = Append(V3, task)
               /\ V1' = V1
               /\ V2' = [V2 EXCEPT ![task] = waiting]

HasNonCanceledWaiter ==
    \E index \in 1..Len(V3) : V2[V3[index]] # canceled

FirstNonCanceledIndex ==
    CHOOSE index \in 1..Len(V3) :
        /\ V2[V3[index]] # canceled
        /\ \A earlier \in 1..Len(V3) :
               earlier < index => V2[V3[earlier]] = canceled

Release(task) ==
    /\ V2[task] = acquired
    /\ V1 = locked
    /\ V3' = V3
    /\ V1' = unlocked
    /\ IF HasNonCanceledWaiter
          THEN LET waiter == V3[FirstNonCanceledIndex]
               IN V2' = [V2 EXCEPT ![task] = done,
                                    ![waiter] = wakeup]
          ELSE V2' = [V2 EXCEPT ![task] = done]

CompleteWakeup(task) ==
    /\ V2[task] = wakeup
    /\ V1 = unlocked
    /\ V3' = SelectSeq(V3, LAMBDA waiter : waiter # task)
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]

A1(task) ==
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

TerminationStutter ==
    /\ \A task \in Tasks : V2[task] \in {done, canceled}
    /\ UNCHANGED vars

Next ==
    \E task \in Tasks :
        \/ Acquire(task)
        \/ Release(task)
        \/ CompleteWakeup(task)
        \/ A1(task)
        \/ TerminationStutter

O1 ==
    /\ V3 \in Seq(Tasks)
    /\ V1 \in LockStates
    /\ V2 \in [Tasks -> TaskStates]

O2 ==
    Cardinality({task \in Tasks : V2[task] = acquired}) <= 1

O3 ==
    <> (\A task \in Tasks : V2[task] \in {done, canceled})

O4 ==
    (V1 = locked) ~> (V1 = unlocked)

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A task \in Tasks :
           /\ WF_vars(Acquire(task))
           /\ WF_vars(Release(task))
           /\ WF_vars(CompleteWakeup(task))

=============================================================================
