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

\* The task identifiers form a denumerable set.
TP1Assumptions == IsDenumerableSet(Task)

O38 == V1 \in [Task -> {O33, O28, O30, O21, O27, O25}]

Init ==
    /\ TP1Assumptions
    /\ V1 = [t \in Task |-> O33]

A5(T) ==
    /\ T \in SUBSET O39
    /\ T # {}
    /\ V1' = [t \in Task |-> IF t \in T THEN O28 ELSE V1[t]]

A7(T) ==
    /\ T \in SUBSET O15
    /\ T # {}
    /\ V1' = [t \in Task |-> IF t \in T THEN O30 ELSE V1[t]]

A2(T) ==
    /\ T \in SUBSET (O15 \cup O17)
    /\ T # {}
    /\ V1' = [t \in Task |-> IF t \in T THEN O27 ELSE V1[t]]

A1(T) ==
    /\ T \in SUBSET O17
    /\ T # {}
    /\ V1' = [t \in Task |-> IF t \in T THEN O21 ELSE V1[t]]

A6(T) ==
    /\ T \in SUBSET O2
    /\ T # {}
    /\ V1' = [t \in Task |-> IF t \in T THEN O30 ELSE V1[t]]

A4(T) ==
    /\ T \in SUBSET O2
    /\ T # {}
    /\ V1' = [t \in Task |-> IF t \in T THEN O27 ELSE V1[t]]

A3(T) ==
    /\ T \in SUBSET O14
    /\ T # {}
    /\ V1' = [t \in Task |-> IF t \in T THEN O25 ELSE V1[t]]

A8 ==
    /\ O2 = {}
    /\ O14 = {}
    /\ UNCHANGED V1

Next ==
    \/ (\E T \in SUBSET Task : A5(T))
    \/ (\E T \in SUBSET Task : A7(T))
    \/ (\E T \in SUBSET Task : A2(T))
    \/ (\E T \in SUBSET Task : A1(T))
    \/ (\E T \in SUBSET Task : A6(T))
    \/ (\E T \in SUBSET Task : A4(T))
    \/ (\E T \in SUBSET Task : A3(T))
    \/ A8

\* Processing has strong fairness. Finalizing has weak fairness.
O10 ==
    /\ \A t \in Task : SF_vars(A4({t}))
    /\ \A t \in Task : WF_vars(A3({t}))

Spec == Init /\ [][Next]_vars /\ O10

\* A finalized task remains finalized.
O13 ==
    \A t \in Task : [](V1[t] = O25 => [](V1[t] = O25))

\* An assigned task later returns to staged or becomes processed.
O5 ==
    \A t \in Task :
        (V1[t] = O21) ~> ((V1[t] = O30) \/ (V1[t] = O27))

\* Infinitely many assignments require later processing.
O7 ==
    \A t \in Task :
        ([]<>(V1[t] = O21)) => <>(V1[t] = O27)

\* A processed task later becomes finalized.
O6 ==
    \A t \in Task : (V1[t] = O27) ~> (V1[t] = O25)

\* After registration, a task can stably remain registered or staged,
\* or it can stably reach finalized.
O8 ==
    \A t \in Task :
        (V1[t] = O28) ~>
          (<>([](V1[t] = O28)) \/ <>([](V1[t] = O30)) \/
           <>([](V1[t] = O25)))

\* These aliases retain the complete public operator interface.
O1  == {O33, O28, O30, O21, O27, O25}
O3  == O39
O4  == O15
O9  == O17
O12 == O2
O16 == O14
O18 == O11
O19 == O38
O20 == O13
O22 == O5
O23 == O7
O24 == O6
O26 == O8
O29 == O10
O31 == TP1Assumptions
O32 == Init
O34 == Next
O35 == Spec
O36 == O1
O37 == O38

=============================================================================
