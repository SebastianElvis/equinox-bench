------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Sequences

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V3, V1, V2

\* The first sequence member that cancellation did not mark.
HasLiveWaiter ==
  \E index \in 1..Len(V3) : V2[V3[index]] # canceled

HasLiveWakeup ==
  \E task \in Tasks : V2[task] = wakeup

FirstLiveWaiter ==
  CHOOSE task \in Tasks :
    \E index \in 1..Len(V3) :
      /\ V3[index] = task
      /\ V2[task] # canceled
      /\ \A earlier \in 1..(index - 1) : V2[V3[earlier]] = canceled

\* Remove the unique queue member for task.
RemoveWaiter(task) ==
  LET index == CHOOSE position \in 1..Len(V3) : V3[position] = task
  IN [position \in 1..(Len(V3) - 1) |->
        IF position < index
        THEN V3[position]
        ELSE V3[position + 1]]

Init ==
  /\ V3 = << >>
  /\ V1 = unlocked
  /\ V2 = [task \in Tasks |-> running]

\* A running task either gets the free lock or joins the waiter sequence.
A1(task) ==
  /\ V2[task] = running
  /\ IF /\ ~HasLiveWakeup
        /\ V3 = << >>
        /\ V1 = unlocked
     THEN /\ V1' = locked
          /\ V2' = [V2 EXCEPT ![task] = acquired]
          /\ UNCHANGED V3
     ELSE /\ UNCHANGED V1
          /\ V2' = [V2 EXCEPT ![task] = waiting]
          /\ V3' = Append(V3, task)

\* A holder releases the lock.  Canceled queue members stay in the sequence.
A4(task) ==
  /\ V2[task] = acquired
  /\ V1' = unlocked
  /\ V3' = V3
  /\ IF HasLiveWaiter
     THEN V2' = [V2 EXCEPT ![task] = done,
                           ![FirstLiveWaiter] = wakeup]
     ELSE V2' = [V2 EXCEPT ![task] = done]

\* A woken waiter takes the unlocked lock and leaves the sequence.
A5(task) ==
  /\ V2[task] = wakeup
  /\ V1 = unlocked
  /\ \E position \in 1..Len(V3) : V3[position] = task
  /\ V1' = locked
  /\ V2' = [V2 EXCEPT ![task] = acquired]
  /\ V3' = RemoveWaiter(task)

\* Cancellation can occur in every task state.  It does not change the lock.
A2(task) ==
  /\ V2' = [V2 EXCEPT ![task] = canceled]
  /\ UNCHANGED <<V3, V1>>

\* This is the specified terminal stutter action.
A3 ==
  /\ \A task \in Tasks : V2[task] \in {done, canceled}
  /\ UNCHANGED <<V3, V1, V2>>

Next ==
  \/ \E task \in Tasks :
       \/ A1(task)
       \/ A4(task)
       \/ A5(task)
       \/ A2(task)
  \/ A3

\* The five interface predicates describe type, safety, and termination.
O1 == V3 \in Seq(Tasks)

O2 == V1 \in {locked, unlocked}

O3 == V2 \in [Tasks -> {running, acquired, waiting, wakeup, canceled, done}]

O4 ==
  \A first \in Tasks :
    \A second \in Tasks :
      (V2[first] = acquired /\ V2[second] = acquired) => first = second

O5 ==
  \A task \in Tasks : <>(V2[task] = done \/ V2[task] = canceled)

Spec ==
  /\ Init
  /\ [][Next]_<<V3, V1, V2>>
  /\ \A task \in Tasks :
       /\ WF_<<V3, V1, V2>>(A1(task))
       /\ WF_<<V3, V1, V2>>(A4(task))
       /\ WF_<<V3, V1, V2>>(A5(task))

=============================================================================
