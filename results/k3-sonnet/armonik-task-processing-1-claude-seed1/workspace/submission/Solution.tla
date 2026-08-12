---------------------------- MODULE Solution ----------------------------
(* Abstract task lifecycle of a distributed scheduler.                    *)

EXTENDS FiniteSets

CONSTANTS
    Task,               \* a denumerable (here: finite) set of task ids
    IsDenumerableSet(_)  \* replaced by IsFiniteSet in the finite evaluation

VARIABLES V1

vars == <<V1>>

TP1Assumptions == IsDenumerableSet(Task)
ASSUME TP1Assumptions

----------------------------------------------------------------------------
(* Lifecycle states. *)

O33 == "Unknown"
O28 == "Registered"
O30 == "Staged"
O21 == "Assigned"
O27 == "Processed"
O25 == "Finalized"

States == {O33, O28, O30, O21, O27, O25}

----------------------------------------------------------------------------
(* State sets: tasks currently in each lifecycle state. *)

O39 == {t \in Task : V1[t] = O33}   \* unknown tasks
O15 == {t \in Task : V1[t] = O28}   \* registered tasks
O17 == {t \in Task : V1[t] = O30}   \* staged tasks
O2  == {t \in Task : V1[t] = O21}   \* assigned tasks
O14 == {t \in Task : V1[t] = O27}   \* processed tasks
O11 == {t \in Task : V1[t] = O25}   \* finalized tasks

----------------------------------------------------------------------------
(* Type correctness. *)

O38 == V1 \in [Task -> States]

----------------------------------------------------------------------------
(* Initial condition: every task starts unknown. *)

Init == V1 = [t \in Task |-> O33]

----------------------------------------------------------------------------
(* Actions. Each atomically moves a nonempty set of tasks T between states
   and leaves every task outside T unchanged. *)

A5(T) == /\ T # {}
         /\ T \subseteq O39
         /\ V1' = [t \in Task |-> IF t \in T THEN O28 ELSE V1[t]]

A7(T) == /\ T # {}
         /\ T \subseteq O15
         /\ V1' = [t \in Task |-> IF t \in T THEN O30 ELSE V1[t]]

A2(T) == /\ T # {}
         /\ T \subseteq (O15 \cup O17)
         /\ V1' = [t \in Task |-> IF t \in T THEN O27 ELSE V1[t]]

A1(T) == /\ T # {}
         /\ T \subseteq O17
         /\ V1' = [t \in Task |-> IF t \in T THEN O21 ELSE V1[t]]

A6(T) == /\ T # {}
         /\ T \subseteq O2
         /\ V1' = [t \in Task |-> IF t \in T THEN O30 ELSE V1[t]]

A4(T) == /\ T # {}
         /\ T \subseteq O2
         /\ V1' = [t \in Task |-> IF t \in T THEN O27 ELSE V1[t]]

A3(T) == /\ T # {}
         /\ T \subseteq O14
         /\ V1' = [t \in Task |-> IF t \in T THEN O25 ELSE V1[t]]

A8 == /\ O2 = {}
      /\ O14 = {}
      /\ UNCHANGED V1

Next == \/ \E T \in SUBSET Task : A5(T) \/ A7(T) \/ A2(T) \/ A1(T) \/ A6(T) \/ A4(T) \/ A3(T)
        \/ A8

----------------------------------------------------------------------------
(* Fairness: strong fairness on processing a singleton task, weak fairness
   on finalizing a singleton task. *)

O10 == /\ \A t \in Task : SF_vars(A2({t}) \/ A4({t}))
       /\ \A t \in Task : WF_vars(A3({t}))

Spec == Init /\ [][Next]_vars /\ O10

----------------------------------------------------------------------------
(* Properties. *)

\* Once a task is finalized, it stays finalized forever.
O13 == \A t \in Task : [](V1[t] = O25 => [](V1[t] = O25))

\* An assigned task eventually becomes staged or processed.
O5 == \A t \in Task : (V1[t] = O21) ~> (V1[t] = O30 \/ V1[t] = O27)

\* A task that is assigned infinitely often eventually becomes processed.
O7 == \A t \in Task : ([]<>(V1[t] = O21)) => <>(V1[t] = O27)

\* A processed task eventually becomes finalized.
O6 == \A t \in Task : (V1[t] = O27) ~> (V1[t] = O25)

\* The three stable outcomes permitted after a task becomes registered:
\* it eventually rests in Staged, Processed, or Finalized.
O8 == \A t \in Task : (V1[t] = O28) ~> (V1[t] \in {O30, O27, O25})

============================================================================
