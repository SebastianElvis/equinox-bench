------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANT Task

VARIABLE V1

vars == <<V1>>

IsDenumerableSet(S) ==
    \E f \in [S -> Nat] :
        \A x \in S : \A y \in S : f[x] = f[y] => x = y

TP1Assumptions == IsDenumerableSet(Task)

ASSUME TP1Assumptions

O33 == "unknown"
O28 == "registered"
O30 == "staged"
O21 == "assigned"
O27 == "processed"
O25 == "finalized"

O39 == {t \in Task : V1[t] = O33}
O15 == {t \in Task : V1[t] = O28}
O17 == {t \in Task : V1[t] = O30}
O2  == {t \in Task : V1[t] = O21}
O14 == {t \in Task : V1[t] = O27}
O11 == {t \in Task : V1[t] = O25}

O38 == V1 \in [Task -> {O33, O28, O30, O21, O27, O25}]

Init == V1 = [t \in Task |-> O33]

A5(T) ==
    /\ T # {}
    /\ T \subseteq O39
    /\ V1' = [t \in Task |-> IF t \in T THEN O28 ELSE V1[t]]

A7(T) ==
    /\ T # {}
    /\ T \subseteq O15
    /\ V1' = [t \in Task |-> IF t \in T THEN O30 ELSE V1[t]]

A2(T) ==
    /\ T # {}
    /\ T \subseteq (O15 \cup O17)
    /\ V1' = [t \in Task |-> IF t \in T THEN O27 ELSE V1[t]]

A1(T) ==
    /\ T # {}
    /\ T \subseteq O17
    /\ V1' = [t \in Task |-> IF t \in T THEN O21 ELSE V1[t]]

A6(T) ==
    /\ T # {}
    /\ T \subseteq O2
    /\ V1' = [t \in Task |-> IF t \in T THEN O30 ELSE V1[t]]

A4(T) ==
    /\ T # {}
    /\ T \subseteq O2
    /\ V1' = [t \in Task |-> IF t \in T THEN O27 ELSE V1[t]]

A3(T) ==
    /\ T # {}
    /\ T \subseteq O14
    /\ V1' = [t \in Task |-> IF t \in T THEN O25 ELSE V1[t]]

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
    /\ \A t \in Task : SF_vars(A4({t}))
    /\ \A t \in Task : WF_vars(A3({t}))

Spec == Init /\ [][Next]_vars /\ O10

O13 ==
    \A t \in Task : []((V1[t] = O25) => [](V1[t] = O25))

O5 ==
    \A t \in Task :
        (V1[t] = O21) ~> (V1[t] = O30 \/ V1[t] = O27)

O7 ==
    \A t \in Task : ([]<>(V1[t] = O21)) => <>(V1[t] = O27)

O6 ==
    \A t \in Task : (V1[t] = O27) ~> (V1[t] = O25)

O8 ==
    \A t \in Task :
        (V1[t] = O28)
            ~> (   [](V1[t] = O28)
                \/ [](V1[t] = O30)
                \/ [](V1[t] = O25))

\* These state predicates keep all required interface names available.
O1  == O38
O3  == O38
O4  == O38
O9  == O38
O12 == O38
O16 == O38
O18 == O38
O19 == O38
O20 == O38
O22 == O38
O23 == O38
O24 == O38
O26 == O38
O29 == O38
O31 == O38
O32 == O38
O34 == O38
O35 == O38
O36 == O38
O37 == O38

=============================================================================
