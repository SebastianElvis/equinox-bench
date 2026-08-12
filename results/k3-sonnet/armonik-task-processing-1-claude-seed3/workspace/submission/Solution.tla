---------------------------- MODULE Solution ----------------------------
(* Abstract task lifecycle of a distributed scheduler.                    *)
EXTENDS Naturals, FiniteSets

CONSTANTS
    Task,
    IsDenumerableSet(_)

VARIABLES V1

vars == <<V1>>

TP1Assumptions == IsDenumerableSet(Task)

ASSUME TP1Assumptions

-----------------------------------------------------------------------------
(* Lifecycle states. *)

O33 == "Unknown"
O28 == "Registered"
O30 == "Staged"
O21 == "Assigned"
O27 == "Processed"
O25 == "Finalized"

AllStates == {O33, O28, O30, O21, O27, O25}

-----------------------------------------------------------------------------
(* State sets: tasks currently occupying each lifecycle state. *)

O39 == {t \in Task : V1[t] = O33}   \* unknown
O15 == {t \in Task : V1[t] = O28}   \* registered
O17 == {t \in Task : V1[t] = O30}   \* staged
O2  == {t \in Task : V1[t] = O21}   \* assigned
O14 == {t \in Task : V1[t] = O27}   \* processed
O11 == {t \in Task : V1[t] = O25}   \* finalized

-----------------------------------------------------------------------------
(* Init *)

Init == V1 = [t \in Task |-> O33]

-----------------------------------------------------------------------------
(* Transitions. Each action atomically moves a nonempty set T of tasks
   from an eligible source state to a target state, leaving every task
   outside T unchanged. *)

MoveTo(T, s) == V1' = [t \in Task |-> IF t \in T THEN s ELSE V1[t]]

A5(T) == \* unknown -> registered
    /\ T # {}
    /\ T \subseteq O39
    /\ MoveTo(T, O28)

A7(T) == \* registered -> staged
    /\ T # {}
    /\ T \subseteq O15
    /\ MoveTo(T, O30)

A2(T) == \* registered or staged -> processed (discard bypass)
    /\ T # {}
    /\ T \subseteq (O15 \cup O17)
    /\ MoveTo(T, O27)

A1(T) == \* staged -> assigned
    /\ T # {}
    /\ T \subseteq O17
    /\ MoveTo(T, O21)

A6(T) == \* assigned -> staged (release)
    /\ T # {}
    /\ T \subseteq O2
    /\ MoveTo(T, O30)

A4(T) == \* assigned -> processed
    /\ T # {}
    /\ T \subseteq O2
    /\ MoveTo(T, O27)

A3(T) == \* processed -> finalized
    /\ T # {}
    /\ T \subseteq O14
    /\ MoveTo(T, O25)

A8 == \* idle step, enabled only when nothing is assigned or processed
    /\ (O2 \cup O14) = {}
    /\ UNCHANGED V1

Next ==
    \/ \E T \in SUBSET Task : A5(T)
    \/ \E T \in SUBSET Task : A7(T)
    \/ \E T \in SUBSET Task : A2(T)
    \/ \E T \in SUBSET Task : A1(T)
    \/ \E T \in SUBSET Task : A6(T)
    \/ \E T \in SUBSET Task : A4(T)
    \/ \E T \in SUBSET Task : A3(T)
    \/ A8

-----------------------------------------------------------------------------
(* Fairness: for every task, strong fairness on processing that singleton
   task (either the direct discard bypass or the normal assigned path),
   and weak fairness on finalizing that singleton task. *)

O10 ==
    \A t \in Task :
        /\ SF_vars(A2({t}) \/ A4({t}))
        /\ WF_vars(A3({t}))

Spec == Init /\ [][Next]_vars /\ O10

-----------------------------------------------------------------------------
(* Properties. *)

O38 == \A t \in Task : V1[t] \in AllStates

O13 == \A t \in Task : [](V1[t] = O25 => [](V1[t] = O25))

O5 == \A t \in Task : [](V1[t] = O21 => <>(V1[t] \in {O30, O27}))

O7 == \A t \in Task : ([]<>(V1[t] = O21)) => <>(V1[t] = O27)

O6 == \A t \in Task : [](V1[t] = O27 => <>(V1[t] = O25))

O8 == \A t \in Task : (V1[t] = O28) ~> (V1[t] \in {O30, O27, O25})

=============================================================================
