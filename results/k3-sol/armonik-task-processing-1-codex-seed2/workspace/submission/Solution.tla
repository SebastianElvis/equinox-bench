------------------------------ MODULE Solution ------------------------------
EXTENDS FiniteSets

CONSTANTS Task, IsDenumerableSet(_)

VARIABLE V1

vars == <<V1>>

\* Lifecycle states.
O33 == "unknown"
O28 == "registered"
O30 == "staged"
O21 == "assigned"
O27 == "processed"
O25 == "finalized"

\* Sets of tasks in each lifecycle state.
O39 == {t \in Task : V1[t] = O33}
O15 == {t \in Task : V1[t] = O28}
O17 == {t \in Task : V1[t] = O30}
O2  == {t \in Task : V1[t] = O21}
O14 == {t \in Task : V1[t] = O27}
O11 == {t \in Task : V1[t] = O25}

TP1Assumptions == IsDenumerableSet(Task)

O38 == V1 \in [Task -> {O33, O28, O30, O21, O27, O25}]

Init == V1 = [t \in Task |-> O33]

UpdateTasks(T, newState) ==
    V1' = [t \in Task |-> IF t \in T THEN newState ELSE V1[t]]

A5(T) ==
    /\ T # {}
    /\ T \subseteq O39
    /\ UpdateTasks(T, O28)

A7(T) ==
    /\ T # {}
    /\ T \subseteq O15
    /\ UpdateTasks(T, O30)

A2(T) ==
    /\ T # {}
    /\ T \subseteq (O15 \cup O17)
    /\ UpdateTasks(T, O27)

A1(T) ==
    /\ T # {}
    /\ T \subseteq O17
    /\ UpdateTasks(T, O21)

A6(T) ==
    /\ T # {}
    /\ T \subseteq O2
    /\ UpdateTasks(T, O30)

A4(T) ==
    /\ T # {}
    /\ T \subseteq O2
    /\ UpdateTasks(T, O27)

A3(T) ==
    /\ T # {}
    /\ T \subseteq O14
    /\ UpdateTasks(T, O25)

A8 ==
    /\ O2 = {}
    /\ O14 = {}
    /\ UNCHANGED vars

Next ==
    \/ \E T \in SUBSET Task : A5(T)
    \/ \E T \in SUBSET Task : A7(T)
    \/ \E T \in SUBSET Task : A2(T)
    \/ \E T \in SUBSET Task : A1(T)
    \/ \E T \in SUBSET Task : A6(T)
    \/ \E T \in SUBSET Task : A4(T)
    \/ \E T \in SUBSET Task : A3(T)
    \/ A8

O10 ==
    \A t \in Task :
        /\ SF_vars(A4({t}))
        /\ WF_vars(A3({t}))

Spec == Init /\ [][Next]_vars /\ O10

\* A finalized task stays finalized.
O13 ==
    \A t \in Task :
        [](V1[t] = O25 => [](V1[t] = O25))

\* An assigned task becomes staged or processed.
O5 ==
    \A t \in Task :
        (V1[t] = O21) ~> (V1[t] \in {O30, O27})

\* A task that is assigned infinitely often becomes processed.
O7 ==
    \A t \in Task :
        ([]<>(V1[t] = O21)) => <>(V1[t] = O27)

\* A processed task becomes finalized.
O6 ==
    \A t \in Task :
        (V1[t] = O27) ~> (V1[t] = O25)

\* A registered task reaches one of the three stable outcomes.
O8 ==
    \A t \in Task :
        (V1[t] = O28)
          ~> (   [](V1[t] = O28)
              \/ [](V1[t] = O30)
              \/ [](V1[t] = O25))

\* The interface declares these additional zero-argument operators.
O1  == TRUE
O3  == TRUE
O4  == TRUE
O9  == TRUE
O12 == TRUE
O16 == TRUE
O18 == TRUE
O19 == TRUE
O20 == TRUE
O22 == TRUE
O23 == TRUE
O24 == TRUE
O26 == TRUE
O29 == TRUE
O31 == TRUE
O32 == TRUE
O34 == TRUE
O35 == TRUE
O36 == TRUE
O37 == TRUE

=============================================================================
