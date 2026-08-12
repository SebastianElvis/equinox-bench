------------------------------- MODULE Solution -------------------------------
EXTENDS FiniteSets

CONSTANTS Task, IsDenumerableSet(_)

VARIABLE V1

\* The six values are the lifecycle states.
O33 == "unknown"
O28 == "registered"
O30 == "staged"
O21 == "assigned"
O27 == "processed"
O25 == "finalized"

\* Each set contains one lifecycle state.
O39 == {O33}
O15 == {O28}
O17 == {O30}
O2  == {O21}
O14 == {O27}
O11 == {O25}

O1 == O39 \cup O15 \cup O17 \cup O2 \cup O14 \cup O11
O3 == {t \in Task : V1[t] \in O39}
O4 == {t \in Task : V1[t] \in O15}
O9 == {t \in Task : V1[t] \in O17}
O12 == {t \in Task : V1[t] \in O2}
O16 == {t \in Task : V1[t] \in O14}
O18 == {t \in Task : V1[t] \in O11}
O19 == Task \ O3
O20 == Task \ O18
O22 == O15 \cup O17
O23 == O17 \cup O14
O24 == O2 \cup O14
O26 == O11 \subseteq O1
O29 == O39 \subseteq O1
O31 == O15 \subseteq O1
O32 == O17 \subseteq O1
O34 == O2 \subseteq O1
O35 == O14 \subseteq O1
O36 == O11 \subseteq O1
O37 == O1 = {O33, O28, O30, O21, O27, O25}

vars == <<V1>>

TP1Assumptions == IsDenumerableSet(Task)

O38 == V1 \in [Task -> O1]

Init ==
    /\ TP1Assumptions
    /\ V1 = [t \in Task |-> O33]

CanMove(T, From) ==
    /\ T # {}
    /\ T \subseteq Task
    /\ \A t \in T : V1[t] \in From

MoveTo(T, To) ==
    V1' = [t \in Task |-> IF t \in T THEN To ELSE V1[t]]

A5(T) ==
    /\ CanMove(T, O39)
    /\ MoveTo(T, O28)

A7(T) ==
    /\ CanMove(T, O15)
    /\ MoveTo(T, O30)

A2(T) ==
    /\ CanMove(T, O22)
    /\ MoveTo(T, O27)

A1(T) ==
    /\ CanMove(T, O17)
    /\ MoveTo(T, O21)

A6(T) ==
    /\ CanMove(T, O2)
    /\ MoveTo(T, O30)

A4(T) ==
    /\ CanMove(T, O2)
    /\ MoveTo(T, O27)

A3(T) ==
    /\ CanMove(T, O14)
    /\ MoveTo(T, O25)

A8 ==
    /\ \A t \in Task : V1[t] \notin O24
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

\* Process assigned tasks fairly. Finalize processed tasks fairly.
O10 ==
    /\ \A t \in Task : SF_vars(A4({t}))
    /\ \A t \in Task : WF_vars(A3({t}))

Spec == Init /\ [][Next]_vars /\ O10

\* A finalized task cannot change state.
O13 ==
    \A t \in Task : [](V1[t] = O25 => [](V1[t] = O25))

\* An assigned task is later released or processed.
O5 ==
    \A t \in Task : (V1[t] = O21) ~> (V1[t] \in (O17 \cup O14))

\* Infinite assignment causes processing.
O7 ==
    \A t \in Task : ([]<>(V1[t] = O21)) ~> <>(V1[t] = O27)

\* A processed task is later finalized.
O6 ==
    \A t \in Task : (V1[t] = O27) ~> (V1[t] = O25)

\* A registered task has one stable outcome.
O8 ==
    \A t \in Task :
        (V1[t] = O28) ~>
            (<>[](V1[t] = O28)
             \/ <>[](V1[t] = O30)
             \/ <>[](V1[t] = O25))

=============================================================================
