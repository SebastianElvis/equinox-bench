------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS Tasks,
          running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V3, V1, V2

vars == <<V3, V1, V2>>

\* Return the range of f.
O3(f) == {f[x] : x \in DOMAIN f}

AllCanceledWaiters ==
    \A task \in O3(V3) : V2[task] = canceled

NoWakeup ==
    wakeup \notin O3(V2)

CanAcquireNow ==
    /\ V1 = unlocked
    /\ NoWakeup
    /\ AllCanceledWaiters

Init ==
    /\ V3 = <<>>
    /\ V1 = unlocked
    /\ V2 = [task \in Tasks |-> running]

\* A1 is the fixed acquire action.
A1(task) ==
    /\ V2[task] = running
    /\ IF CanAcquireNow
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

HasNonCanceledWaiter ==
    \E i \in 1..Len(V3) : V2[V3[i]] # canceled

FirstNonCanceledIndex ==
    CHOOSE i \in 1..Len(V3) :
        /\ V2[V3[i]] # canceled
        /\ \A j \in 1..(i - 1) : V2[V3[j]] = canceled

Release(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ V3' = V3
    /\ IF HasNonCanceledWaiter
          THEN V2' = [V2 EXCEPT
                          ![task] = done,
                          ![V3[FirstNonCanceledIndex]] = wakeup]
          ELSE V2' = [V2 EXCEPT ![task] = done]

RemoveTask(q, task) ==
    SelectSeq(q, LAMBDA member : member # task)

WakeupComplete(task) ==
    /\ V2[task] = wakeup
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = RemoveTask(V3, task)

AllTerminated ==
    \A task \in Tasks : V2[task] \in {done, canceled}

TerminationStutter ==
    /\ AllTerminated
    /\ UNCHANGED vars

Next ==
    \/ \E task \in Tasks :
           \/ A1(task)
           \/ Cancel(task)
           \/ Release(task)
           \/ WakeupComplete(task)
    \/ TerminationStutter

O1 ==
    /\ V3 \in Seq(Tasks)
    /\ V1 \in {locked, unlocked}
    /\ V2 \in [Tasks ->
                 {running, acquired, waiting, wakeup, canceled, done}]

O2 ==
    Cardinality({task \in Tasks : V2[task] = acquired}) <= 1

O4 ==
    (V1 = locked) ~> (V1 = unlocked)

O5 ==
    <>AllTerminated

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A task \in Tasks :
           /\ WF_vars(A1(task))
           /\ WF_vars(Release(task))
           /\ WF_vars(WakeupComplete(task))

=============================================================================
