---------------- MODULE Solution ----------------
EXTENDS Naturals, Sequences

CONSTANTS Tasks,
          running,
          acquired,
          waiting,
          wakeup,
          canceled,
          done,
          locked,
          unlocked

VARIABLES V3, V1, V2

vars == <<V3, V1, V2>>

TaskStates == {running, acquired, waiting, wakeup, canceled, done}

NoWakeup == \A task \in Tasks : V2[task] # wakeup

HasNonCanceledWaiter ==
    \E index \in DOMAIN V3 : V2[V3[index]] # canceled

FirstNonCanceledIndex ==
    CHOOSE index \in DOMAIN V3 :
        /\ V2[V3[index]] # canceled
        /\ \A earlier \in 1 .. (index - 1) :
            V2[V3[earlier]] = canceled

FirstNonCanceledWaiter == V3[FirstNonCanceledIndex]

RemoveTask(queue, task) ==
    SelectSeq(queue, LAMBDA queued : queued # task)

Init ==
    /\ V3 = <<>>
    /\ V1 = unlocked
    /\ V2 = [task \in Tasks |-> running]

Cancel(task) ==
    /\ V2[task] = waiting
    /\ V2' = [V2 EXCEPT ![task] = canceled]
    /\ UNCHANGED <<V3, V1>>

Acquire(task) ==
    /\ V2[task] = running
    /\ IF /\ V1 = unlocked
          /\ V3 = <<>>
          /\ NoWakeup
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ UNCHANGED V3
       ELSE /\ V3' = Append(V3, task)
            /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ UNCHANGED V1

Release(task) ==
    /\ V2[task] = acquired
    /\ V1' = unlocked
    /\ V2' =
        IF HasNonCanceledWaiter
        THEN [V2 EXCEPT ![task] = done,
                        ![FirstNonCanceledWaiter] = wakeup]
        ELSE [V2 EXCEPT ![task] = done]
    /\ UNCHANGED V3

Wakeup(task) ==
    /\ V2[task] = wakeup
    /\ V1 = unlocked
    /\ V1' = locked
    /\ V2' = [V2 EXCEPT ![task] = acquired]
    /\ V3' = RemoveTask(V3, task)

AllFinished == \A task \in Tasks : V2[task] \in {done, canceled}

TerminationStutter ==
    /\ AllFinished
    /\ UNCHANGED vars

A1(task) ==
    \/ Acquire(task)
    \/ Release(task)
    \/ Wakeup(task)

Next ==
    \/ \E task \in Tasks : A1(task)
    \/ \E task \in Tasks : Cancel(task)
    \/ TerminationStutter

TypeOK ==
    /\ V1 \in {locked, unlocked}
    /\ V2 \in [Tasks -> TaskStates]
    /\ V3 \in Seq(Tasks)

MutualExclusion ==
    \A first \in Tasks :
        \A second \in Tasks :
            /\ V2[first] = acquired
            /\ V2[second] = acquired
            => first = second

Termination ==
    \A task \in Tasks :
        <>(V2[task] \in {done, canceled})

LockProgress == (V1 = locked) ~> (V1 = unlocked)

O1 == TypeOK
O2 == MutualExclusion
O3 == Termination
O4 == LockProgress

Spec ==
    Init
    /\ [][Next]_vars
    /\ \A task \in Tasks : WF_vars(A1(task))

=============================================================================
