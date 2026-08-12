---------------- MODULE Solution ----------------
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

NoWakeup ==
    \A task \in Tasks : V2[task] # wakeup

HasNonCanceledWaiter ==
    \E index \in 1..Len(V3) : V2[V3[index]] # canceled

InWaiterSequence(task) ==
    \E index \in 1..Len(V3) : V3[index] = task

FirstNonCanceledIndex ==
    CHOOSE index \in 1..Len(V3) :
        /\ V2[V3[index]] # canceled
        /\ \A earlier \in 1..(index - 1) : V2[V3[earlier]] = canceled

\* A running task either takes the free lock or joins the waiter sequence.
Acquire(task) ==
    /\ V2[task] = running
    /\ IF /\ V1 = unlocked
          /\ V3 = <<>>
          /\ NoWakeup
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ UNCHANGED V3
       ELSE /\ UNCHANGED V1
            /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ V3' = Append(V3, task)

\* A cancellation does not remove the stale waiter entry.
Cancel(task) ==
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

\* A release wakes the first waiter that is not canceled.
Release(task) ==
    /\ V2[task] = acquired
    /\ V1 = locked
    /\ V1' = unlocked
    /\ IF HasNonCanceledWaiter
       THEN V2' = [V2 EXCEPT
                        ![task] = done,
                        ![V3[FirstNonCanceledIndex]] = wakeup]
       ELSE V2' = [V2 EXCEPT ![task] = done]
    /\ UNCHANGED V3

\* The selected waiter takes the lock and removes only its own entry.
Wakeup(task) ==
    /\ V2[task] = wakeup
    /\ V1 = unlocked
    /\ InWaiterSequence(task)
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = SelectSeq(V3, LAMBDA element : element # task)

AllFinished ==
    \A task \in Tasks : V2[task] \in {done, canceled}

TerminationStutter ==
    /\ AllFinished
    /\ UNCHANGED vars

\* This action contains all state changes that belong to one task.
A1(task) ==
    \/ Cancel(task)
    \/ Acquire(task)
    \/ Release(task)
    \/ Wakeup(task)
    \/ TerminationStutter

Next ==
    \E task \in Tasks : A1(task)

TypeOK ==
    /\ V3 \in Seq(Tasks)
    /\ V1 \in LockStates
    /\ V2 \in [Tasks -> TaskStates]

MutualExclusion ==
    Cardinality({task \in Tasks : V2[task] = acquired}) \leq 1

Termination ==
    <>(AllFinished)

LockProgress ==
    (V1 = locked) ~> (V1 = unlocked)

O1 == TypeOK
O2 == MutualExclusion
O3 == Termination
O4 == LockProgress

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A task \in Tasks :
          /\ WF_vars(Acquire(task))
          /\ WF_vars(Release(task))
          /\ WF_vars(Wakeup(task))

=================================================
