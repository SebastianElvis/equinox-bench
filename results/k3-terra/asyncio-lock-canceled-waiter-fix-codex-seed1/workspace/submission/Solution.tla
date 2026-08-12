------------------------------ MODULE Solution ------------------------------
EXTENDS Sequences

CONSTANTS Tasks, running, acquired, waiting, wakeup, canceled, done,
          locked, unlocked

VARIABLES V3, V1, V2

Init ==
    /\ V3 = << >>
    /\ V1 = unlocked
    /\ V2 = [task \in Tasks |-> running]

O1 ==
    /\ V1 \in {locked, unlocked}
    /\ V2 \in [Tasks -> {running, acquired, waiting, wakeup, canceled, done}]
    /\ V3 \in Seq(Tasks)

O2 ==
    \A task1, task2 \in Tasks :
        /\ V2[task1] = acquired
        /\ V2[task2] = acquired
        => task1 = task2

O3(f) ==
    \A index \in DOMAIN V3 : f[V3[index]] = canceled

A1(task) ==
    /\ V2[task] = running
    /\ IF /\ V1 = unlocked
          /\ wakeup \notin Range(V2)
          /\ O3(V2)
       THEN /\ V1' = locked
            /\ V2' = [V2 EXCEPT ![task] = acquired]
            /\ UNCHANGED V3
       ELSE /\ UNCHANGED V1
            /\ V2' = [V2 EXCEPT ![task] = waiting]
            /\ V3' = Append(V3, task)

Next ==
    \/ \E task \in Tasks :
          \/ A1(task)
          \/ /\ V2[task] = waiting
             /\ V2' = [V2 EXCEPT ![task] = canceled]
             /\ UNCHANGED <<V3, V1>>
          \/ /\ V2[task] = acquired
             /\ V1 = locked
             /\ V1' = unlocked
             /\ V2' =
                  IF \E index \in DOMAIN V3 : V2[V3[index]] # canceled
                  THEN LET first ==
                               CHOOSE index \in DOMAIN V3 :
                                   /\ V2[V3[index]] # canceled
                                   /\ \A before \in 1..(index - 1) :
                                          V2[V3[before]] = canceled
                       IN [V2 EXCEPT ![task] = done,
                                     ![V3[first]] = wakeup]
                  ELSE [V2 EXCEPT ![task] = done]
             /\ UNCHANGED V3
          \/ /\ V2[task] = wakeup
             /\ V1 = unlocked
             /\ \E index \in DOMAIN V3 : V3[index] = task
             /\ V1' = locked
             /\ V2' = [V2 EXCEPT ![task] = acquired]
             /\ V3' =
                  LET position ==
                          CHOOSE index \in DOMAIN V3 : V3[index] = task
                  IN [index \in 1..(Len(V3) - 1) |->
                          IF index < position
                          THEN V3[index]
                          ELSE V3[index + 1]]
    \/ /\ \A task \in Tasks : V2[task] \in {done, canceled}
       /\ UNCHANGED <<V3, V1, V2>>

O4 ==
    [](V1 = locked => <>(V1 = unlocked))

O5 ==
    \A task \in Tasks : <>(V2[task] \in {done, canceled})

Spec ==
    /\ Init
    /\ [][Next]_<<V3, V1, V2>>
    /\ \A task \in Tasks :
          /\ WF_<<V3, V1, V2>>(A1(task))
          /\ WF_<<V3, V1, V2>>(
               /\ V2[task] = acquired
               /\ V1 = locked
               /\ V1' = unlocked
               /\ V2' =
                    IF \E index \in DOMAIN V3 : V2[V3[index]] # canceled
                    THEN LET first ==
                                 CHOOSE index \in DOMAIN V3 :
                                     /\ V2[V3[index]] # canceled
                                     /\ \A before \in 1..(index - 1) :
                                            V2[V3[before]] = canceled
                         IN [V2 EXCEPT ![task] = done,
                                       ![V3[first]] = wakeup]
                    ELSE [V2 EXCEPT ![task] = done]
               /\ UNCHANGED V3)
          /\ WF_<<V3, V1, V2>>(
               /\ V2[task] = wakeup
               /\ V1 = unlocked
               /\ \E index \in DOMAIN V3 : V3[index] = task
               /\ V1' = locked
               /\ V2' = [V2 EXCEPT ![task] = acquired]
               /\ V3' =
                    LET position ==
                            CHOOSE index \in DOMAIN V3 : V3[index] = task
                    IN [index \in 1..(Len(V3) - 1) |->
                            IF index < position
                            THEN V3[index]
                            ELSE V3[index + 1]])

=============================================================================
