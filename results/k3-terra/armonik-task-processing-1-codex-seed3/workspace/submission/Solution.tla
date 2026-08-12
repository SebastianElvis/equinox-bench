------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, FiniteSets

(*******************************************************************************
The model has one state variable.  Each task has one lifecycle state.
*******************************************************************************)

CONSTANT Task

VARIABLE V1

vars == <<V1>>

(*******************************************************************************
Lifecycle-state values.
*******************************************************************************)

O33 == "unknown"
O28 == "registered"
O30 == "staged"
O21 == "assigned"
O27 == "processed"
O25 == "finalized"

(*******************************************************************************
The following operators give the singleton sets for each lifecycle state.
*******************************************************************************)

O39 == {O33}
O15 == {O28}
O17 == {O30}
O2  == {O21}
O14 == {O27}
O11 == {O25}

(*******************************************************************************
This definition gives the mathematical assumption.  The supplied model
configuration replaces it with the finite-set test.
*******************************************************************************)

IsDenumerableSet(S) ==
    S = {} \/
    \E f \in [Nat -> S] : \A x \in S : \E n \in Nat : f[n] = x

TP1Assumptions == IsDenumerableSet(Task)

ASSUME TP1Assumptions

(*******************************************************************************
Type and initial state.
*******************************************************************************)

O38 ==
    V1 \in [Task -> O39 \cup O15 \cup O17 \cup O2 \cup O14 \cup O11]

Init == V1 = [t \in Task |-> O33]

(*******************************************************************************
Each lifecycle action changes a nonempty set of eligible tasks.
*******************************************************************************)

A5(T) ==
    /\ T \in SUBSET Task
    /\ T # {}
    /\ \A t \in T : V1[t] \in O39
    /\ V1' = [t \in Task |-> IF t \in T THEN O28 ELSE V1[t]]

A7(T) ==
    /\ T \in SUBSET Task
    /\ T # {}
    /\ \A t \in T : V1[t] \in O15
    /\ V1' = [t \in Task |-> IF t \in T THEN O30 ELSE V1[t]]

A2(T) ==
    /\ T \in SUBSET Task
    /\ T # {}
    /\ \A t \in T : V1[t] \in (O15 \cup O17)
    /\ V1' = [t \in Task |-> IF t \in T THEN O27 ELSE V1[t]]

A1(T) ==
    /\ T \in SUBSET Task
    /\ T # {}
    /\ \A t \in T : V1[t] \in O17
    /\ V1' = [t \in Task |-> IF t \in T THEN O21 ELSE V1[t]]

A6(T) ==
    /\ T \in SUBSET Task
    /\ T # {}
    /\ \A t \in T : V1[t] \in O2
    /\ V1' = [t \in Task |-> IF t \in T THEN O30 ELSE V1[t]]

A4(T) ==
    /\ T \in SUBSET Task
    /\ T # {}
    /\ \A t \in T : V1[t] \in O2
    /\ V1' = [t \in Task |-> IF t \in T THEN O27 ELSE V1[t]]

A3(T) ==
    /\ T \in SUBSET Task
    /\ T # {}
    /\ \A t \in T : V1[t] \in O14
    /\ V1' = [t \in Task |-> IF t \in T THEN O25 ELSE V1[t]]

A8 ==
    /\ \A t \in Task : V1[t] \notin (O2 \cup O14)
    /\ UNCHANGED V1

Next ==
    (\E T \in SUBSET Task :
        \/ A5(T)
        \/ A7(T)
        \/ A2(T)
        \/ A1(T)
        \/ A6(T)
        \/ A4(T)
        \/ A3(T))
    \/ A8

(*******************************************************************************
O10 groups the required fairness conditions.
*******************************************************************************)

O10 ==
    \A t \in Task :
        /\ SF_vars(A4({t}))
        /\ WF_vars(A3({t}))

Spec == Init /\ [][Next]_vars /\ O10

(*******************************************************************************
Safety and liveness properties.
*******************************************************************************)

O13 ==
    \A t \in Task : [](V1[t] = O25 => [](V1[t] = O25))

O5 ==
    \A t \in Task :
        (V1[t] = O21) ~> (V1[t] = O30 \/ V1[t] = O27)

O7 ==
    \A t \in Task :
        ([]<>(V1[t] = O21)) => <>(V1[t] = O27)

O6 ==
    \A t \in Task :
        (V1[t] = O27) ~> (V1[t] = O25)

O8 ==
    \A t \in Task :
        (V1[t] = O28) ~>
            (<>[](V1[t] = O28) \/
             <>[](V1[t] = O30) \/
             <>[](V1[t] = O25))

(*******************************************************************************
These operators give derived lifecycle-state sets.  They add no state or
behavior.
*******************************************************************************)

O1  == O39 \cup O15 \cup O17 \cup O2 \cup O14 \cup O11
O3  == O15 \cup O17
O4  == O17 \cup O2
O9  == O2 \cup O14
O12 == O14 \cup O11
O16 == O39 \cup O15
O18 == O17 \cup O2 \cup O14
O19 == O15 \cup O17 \cup O2 \cup O14 \cup O11
O20 == O39 \cup O15 \cup O17
O22 == O2 \cup O14 \cup O11
O23 == O39 \cup O15 \cup O17 \cup O2
O24 == O15 \cup O17 \cup O2 \cup O14
O26 == O39 \cup O15 \cup O17 \cup O2 \cup O14
O29 == O11
O31 == O39
O32 == O15
O34 == O17
O35 == O2
O36 == O14
O37 == O11

=============================================================================
