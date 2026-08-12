------------------------------- MODULE Solution -------------------------------
EXTENDS Sequences, Naturals

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V3, V1, V2

vars == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}

NoWoken == \A other \in Tasks : V2[other] # wakeup

LiveWaiters == SelectSeq(V3, LAMBDA other : V2[other] # canceled)

RemoveWaiter(queue, task) ==
    SelectSeq(queue, LAMBDA other : other # task)

Init ==
    /\ V3 = <<>>
    /\ V1 = unlocked
    /\ V2 = [task \in Tasks |-> running]

\* A running task either takes a free lock or joins the waiter sequence.
A1(task) ==
    /\ V2[task] = running
    /\ IF /\ NoWoken
          /\ V3 = <<>>
          /\ V1 = unlocked
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ UNCHANGED V3
       ELSE /\ V1' = V1
            /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ V3' = Append(V3, task)

\* A holder releases the lock.  It wakes the first non-canceled waiter.
A4(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ V3' = V3
    /\ IF Len(LiveWaiters) = 0
       THEN V2' = [V2 EXCEPT ![task] = done]
       ELSE V2' = [V2 EXCEPT ![task] = done,
                             ![Head(LiveWaiters)] = wakeup]

\* A marked waiter takes the lock and leaves the waiter sequence.
A5(task) ==
    /\ V2[task] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = RemoveWaiter(V3, task)

\* Cancellation can change a task in every task state.
A2(task) ==
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

\* This is the explicit stutter step after all tasks have terminated.
A3 ==
    /\ \A task \in Tasks : V2[task] \in {done, canceled}
    /\ UNCHANGED vars

Next ==
    \/ (\E task \in Tasks : A1(task) \/ A4(task) \/ A5(task) \/ A2(task))
    \/ A3

\* The first three operators state the type invariant by component.
O1 == V1 \in {locked, unlocked}

O2 == V2 \in [Tasks -> TaskStates]

O3 == V3 \in Seq(Tasks)

\* At most one task has acquired the lock.
O4 ==
    \A first \in Tasks :
        \A second \in Tasks :
            (first # second) =>
                ~((V2[first] = acquired) /\ (V2[second] = acquired))

\* Every task eventually completes normally or is canceled.
O5 == \A task \in Tasks : <>(V2[task] \in {done, canceled})

TypeOK == O1 /\ O2 /\ O3

MutualExclusion == O4

Termination == O5

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A task \in Tasks :
        /\ WF_vars(A1(task))
        /\ WF_vars(A4(task))
        /\ WF_vars(A5(task))

=============================================================================
