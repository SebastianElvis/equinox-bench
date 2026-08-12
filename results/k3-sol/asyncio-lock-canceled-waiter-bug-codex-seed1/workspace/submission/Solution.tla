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

NoWakeupTask ==
    \A task \in Tasks : V2[task] /= wakeup

HasUncanceledWaiter ==
    \E index \in 1..Len(V3) : V2[V3[index]] /= canceled

FirstUncanceledIndex ==
    CHOOSE index \in 1..Len(V3) :
        /\ V2[V3[index]] /= canceled
        /\ \A earlier \in 1..(index - 1) :
               V2[V3[earlier]] = canceled

TaskIsInWaiterSequence(task) ==
    \E index \in 1..Len(V3) : V3[index] = task

TaskPosition(task) ==
    CHOOSE index \in 1..Len(V3) : V3[index] = task

RemoveAt(sequence, position) ==
    SubSeq(sequence, 1, position - 1)
        \o SubSeq(sequence, position + 1, Len(sequence))

Acquire(task) ==
    /\ V2[task] = running
    /\ IF /\ NoWakeupTask
          /\ V3 = <<>>
          /\ V1 = unlocked
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ UNCHANGED V3
       ELSE /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ V3' = Append(V3, task)
            /\ UNCHANGED V1

Cancel(task) ==
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

Release(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ V2' =
           IF HasUncanceledWaiter
           THEN [V2 EXCEPT
                     ![task] = done,
                     ![V3[FirstUncanceledIndex]] = wakeup]
           ELSE [V2 EXCEPT ![task] = done]
    /\ UNCHANGED V3

CompleteWakeup(task) ==
    /\ V2[task] = wakeup
    /\ TaskIsInWaiterSequence(task)
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = RemoveAt(V3, TaskPosition(task))

Terminate ==
    /\ \A task \in Tasks : V2[task] \in {done, canceled}
    /\ UNCHANGED vars

A1(task) == Cancel(task)

Next ==
    \E task \in Tasks :
        \/ A1(task)
        \/ Acquire(task)
        \/ Release(task)
        \/ CompleteWakeup(task)
        \/ Terminate

TypeCorrect ==
    /\ V3 \in Seq(Tasks)
    /\ V1 \in LockStates
    /\ V2 \in [Tasks -> TaskStates]

MutualExclusion ==
    Cardinality({task \in Tasks : V2[task] = acquired}) <= 1

AllTasksTerminated ==
    \A task \in Tasks : V2[task] \in {done, canceled}

O1 == TypeCorrect
O2 == MutualExclusion
O3 == <>AllTasksTerminated
O4 == (V1 = locked) ~> (V1 = unlocked)

Fairness ==
    \A task \in Tasks :
        /\ WF_vars(Acquire(task))
        /\ WF_vars(Release(task))
        /\ WF_vars(CompleteWakeup(task))

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ Fairness

=============================================================================
