------------------------------ MODULE Solution ------------------------------
EXTENDS Sequences

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V3, V1, V2

vars == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}
LockStates == {locked, unlocked}

NoWakeup == \A task \in Tasks : V2[task] # wakeup

EligibleWaiters ==
    SelectSeq(V3, LAMBDA task : V2[task] # canceled)

RemoveFromQueue(task) ==
    SelectSeq(V3, LAMBDA waiter : waiter # task)

Init ==
    /\ V3 = <<>>
    /\ V1 = unlocked
    /\ V2 = [task \in Tasks |-> running]

\* A running task either gets the free lock or joins the waiter sequence.
A1(task) ==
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

\* A holder releases the lock.  It wakes the first non-canceled waiter.
A4(task) ==
    /\ V2[task] = acquired
    /\ V1 = locked
    /\ V1' = unlocked
    /\ V3' = V3
    /\ IF EligibleWaiters = <<>>
       THEN V2' = [V2 EXCEPT ![task] = done]
       ELSE V2' = [V2 EXCEPT ![task] = done,
                              ![Head(EligibleWaiters)] = wakeup]

\* A woken task takes the lock and removes itself from the waiter sequence.
A5(task) ==
    /\ V2[task] = wakeup
    /\ V1 = unlocked
    /\ task \in Range(V3)
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = RemoveFromQueue(task)

\* Cancellation has no task-state precondition.
A2(task) ==
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

\* The designated terminal step does not change the state.
A3 ==
    /\ \A task \in Tasks : V2[task] \in {done, canceled}
    /\ UNCHANGED vars

Next ==
    \/ \E task \in Tasks : A1(task)
    \/ \E task \in Tasks : A4(task)
    \/ \E task \in Tasks : A5(task)
    \/ \E task \in Tasks : A2(task)
    \/ A3

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A task \in Tasks :
         /\ WF_vars(A1(task))
         /\ WF_vars(A4(task))
         /\ WF_vars(A5(task))

\* Observable properties.
O1 == V1 \in LockStates

O2 == V2 \in [Tasks -> TaskStates]

O3 == V3 \in Seq(Tasks)

O4 ==
    \A task1, task2 \in Tasks :
        task1 # task2 =>
            ~(V2[task1] = acquired /\ V2[task2] = acquired)

O5 == \A task \in Tasks : <> (V2[task] \in {done, canceled})

=============================================================================
