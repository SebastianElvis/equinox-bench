------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANT Task
VARIABLE V1

vars == <<V1>>

IsDenumerableSet(S) ==
    \E f \in [S -> Nat] :
        \A x \in S :
            \A y \in S : (f[x] = f[y]) => (x = y)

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

SetState(T, state) ==
    [t \in Task |-> IF t \in T THEN state ELSE V1[t]]

A5(T) ==
    /\ T \in (SUBSET O39) \ {{}}
    /\ V1' = SetState(T, O28)

A7(T) ==
    /\ T \in (SUBSET O15) \ {{}}
    /\ V1' = SetState(T, O30)

A2(T) ==
    /\ T \in (SUBSET (O15 \cup O17)) \ {{}}
    /\ V1' = SetState(T, O27)

A1(T) ==
    /\ T \in (SUBSET O17) \ {{}}
    /\ V1' = SetState(T, O21)

A6(T) ==
    /\ T \in (SUBSET O2) \ {{}}
    /\ V1' = SetState(T, O30)

A4(T) ==
    /\ T \in (SUBSET O2) \ {{}}
    /\ V1' = SetState(T, O27)

A3(T) ==
    /\ T \in (SUBSET O14) \ {{}}
    /\ V1' = SetState(T, O25)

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

O13 ==
    \A t \in Task :
        []((V1[t] = O25) => [](V1[t] = O25))

O5 ==
    \A t \in Task :
        (V1[t] = O21) ~> ((V1[t] = O30) \/ (V1[t] = O27))

O7 ==
    \A t \in Task :
        ([]<>(V1[t] = O21)) => <>(V1[t] = O27)

O6 ==
    \A t \in Task :
        (V1[t] = O27) ~> (V1[t] = O25)

O8 ==
    \A t \in Task :
        (V1[t] = O28) ~>
            (\/ [](V1[t] = O28)
             \/ [](V1[t] = O30)
             \/ [](V1[t] = O25))

\* These names are part of the required module interface.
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
