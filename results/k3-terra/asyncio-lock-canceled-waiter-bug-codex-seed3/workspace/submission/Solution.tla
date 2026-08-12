------------------------------- MODULE Solution -------------------------------
EXTENDS FiniteSets, Sequences

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V3, V1, V2

vars == <<V3, V1, V2>>

Init ==
    /\ V2 = [task \in Tasks |-> running]
    /\ V1 = unlocked
    /\ V3 = <<>>

CanAcquireNow ==
    /\ V1 = unlocked
    /\ V3 = <<>>
    /\ \A task \in Tasks : V2[task] # wakeup

\* Remove the entry at index from a nonempty sequence.
RemoveAt(sequence, index) ==
    [position \in 1..(Len(sequence) - 1) |->
        IF position < index
        THEN sequence[position]
        ELSE sequence[position + 1]]

\* A running task either takes a free lock or joins the waiter sequence.
A1(task) ==
    /\ V2[task] = running
    /\ IF CanAcquireNow
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ UNCHANGED V3
       ELSE /\ V1' = V1
            /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ V3' = Append(V3, task)

Cancel(task) ==
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

\* A release selects the first waiter that was not canceled.
Release(task) ==
    /\ V2[task] = acquired
    /\ V1 = locked
    /\ V1' = unlocked
    /\ V3' = V3
    /\ IF \E index \in 1..Len(V3) : V2[V3[index]] # canceled
       THEN \E index \in 1..Len(V3) :
                /\ V2[V3[index]] # canceled
                /\ \A previous \in 1..(index - 1) :
                     V2[V3[previous]] = canceled
                /\ V2' = [V2 EXCEPT ![task] = done,
                                      ![V3[index]] = wakeup]
       ELSE V2' = [V2 EXCEPT ![task] = done]

\* A selected waiter takes the unlocked lock and removes its own entry.
Wakeup(task) ==
    /\ V2[task] = wakeup
    /\ V1 = unlocked
    /\ \E index \in 1..Len(V3) :
         /\ V3[index] = task
         /\ V3' = RemoveAt(V3, index)
         /\ V1' = locked
         /\ V2' = [V2 EXCEPT ![task] = acquired]

AllFinished ==
    \A task \in Tasks : V2[task] \in {done, canceled}

TerminationStutter ==
    /\ AllFinished
    /\ UNCHANGED vars

Next ==
    \/ \E task \in Tasks :
         \/ Cancel(task)
         \/ A1(task)
         \/ Release(task)
         \/ Wakeup(task)
    \/ TerminationStutter

\* Type correctness.
O1 ==
    /\ V1 \in {locked, unlocked}
    /\ V2 \in [Tasks -> {running, acquired, waiting, wakeup, canceled, done}]
    /\ V3 \in Seq(Tasks)

\* At most one task holds the lock.
O2 ==
    Cardinality({task \in Tasks : V2[task] = acquired}) <= 1

\* Every task eventually leaves the protocol.
O3 ==
    \A task \in Tasks : <>(V2[task] \in {done, canceled})

\* A holder eventually releases the lock.
O4 ==
    (V1 = locked) ~> (V1 = unlocked)

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A task \in Tasks : WF_vars(A1(task))
    /\ \A task \in Tasks : WF_vars(Release(task))
    /\ \A task \in Tasks : WF_vars(Wakeup(task))

=============================================================================
