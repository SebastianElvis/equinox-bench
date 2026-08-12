---------------------------- MODULE Solution ----------------------------
EXTENDS FiniteSets, Naturals, TLC

CONSTANTS
    Task,
    IsDenumerableSet(_)

TP1Assumptions == IsDenumerableSet(Task)

ASSUME TP1Assumptions

\* -------------------------------------------------------------------
\* Lifecycle states.
\* -------------------------------------------------------------------
O33 == "Unknown"
O28 == "Registered"
O30 == "Staged"
O21 == "Assigned"
O27 == "Processed"
O25 == "Finalized"

\* -------------------------------------------------------------------
\* State sets used by the guards and properties below.
\* -------------------------------------------------------------------
O39 == {O33, O28, O30, O21, O27, O25}   \* every allowed lifecycle state
O15 == {O28, O30}                       \* registered or staged
O17 == {O21, O27}                       \* assigned or processed
O2  == {O30, O27}                       \* staged or processed
O14 == {O30, O27, O25}                  \* stable outcomes reachable from registered
O11 == {O25}                            \* finalized (terminal)

VARIABLES V1

vars == <<V1>>

\* -------------------------------------------------------------------
\* Initial state: every task starts unknown.
\* -------------------------------------------------------------------
Init == V1 = [t \in Task |-> O33]

\* -------------------------------------------------------------------
\* Transitions. Each action moves every task in the nonempty argument
\* set T out of the required source state(s) and leaves all other
\* tasks unchanged.
\* -------------------------------------------------------------------
A5(T) == \* register a nonempty set of unknown tasks
    /\ T # {}
    /\ T \subseteq Task
    /\ \A t \in T : V1[t] = O33
    /\ V1' = [t \in Task |-> IF t \in T THEN O28 ELSE V1[t]]

A7(T) == \* stage a nonempty set of registered tasks
    /\ T # {}
    /\ T \subseteq Task
    /\ \A t \in T : V1[t] = O28
    /\ V1' = [t \in Task |-> IF t \in T THEN O30 ELSE V1[t]]

A2(T) == \* discard: registered or staged tasks bypass directly to processed
    /\ T # {}
    /\ T \subseteq Task
    /\ \A t \in T : V1[t] \in O15
    /\ V1' = [t \in Task |-> IF t \in T THEN O27 ELSE V1[t]]

A1(T) == \* assign a nonempty set of staged tasks
    /\ T # {}
    /\ T \subseteq Task
    /\ \A t \in T : V1[t] = O30
    /\ V1' = [t \in Task |-> IF t \in T THEN O21 ELSE V1[t]]

A6(T) == \* release: return a nonempty set of assigned tasks to staged
    /\ T # {}
    /\ T \subseteq Task
    /\ \A t \in T : V1[t] = O21
    /\ V1' = [t \in Task |-> IF t \in T THEN O30 ELSE V1[t]]

A4(T) == \* process a nonempty set of assigned tasks
    /\ T # {}
    /\ T \subseteq Task
    /\ \A t \in T : V1[t] = O21
    /\ V1' = [t \in Task |-> IF t \in T THEN O27 ELSE V1[t]]

A3(T) == \* finalize a nonempty set of processed tasks
    /\ T # {}
    /\ T \subseteq Task
    /\ \A t \in T : V1[t] = O27
    /\ V1' = [t \in Task |-> IF t \in T THEN O25 ELSE V1[t]]

A8 == \* idle step, enabled only while no task is assigned or processed
    /\ \A t \in Task : V1[t] \notin O17
    /\ UNCHANGED V1

Next ==
    \/ \E T \in SUBSET Task : A5(T) \/ A7(T) \/ A2(T) \/ A1(T) \/ A6(T) \/ A4(T) \/ A3(T)
    \/ A8

\* -------------------------------------------------------------------
\* Fairness: for every task, processing it is strongly fair and
\* finalizing it is weakly fair.
\* -------------------------------------------------------------------
Process(t)  == A2({t}) \/ A4({t})
Finalize(t) == A3({t})

O10 == \A t \in Task : SF_vars(Process(t)) /\ WF_vars(Finalize(t))

Spec == Init /\ [][Next]_vars /\ O10

\* -------------------------------------------------------------------
\* Properties.
\* -------------------------------------------------------------------
O38 == V1 \in [Task -> O39]

O13 == \A t \in Task : [](V1[t] = O25 => [](V1[t] = O25))

O5 == \A t \in Task : (V1[t] = O21) ~> (V1[t] \in O2)

O7 == \A t \in Task : ([]<>(V1[t] = O21)) => <>(V1[t] = O27)

O6 == \A t \in Task : (V1[t] = O27) ~> (V1[t] = O25)

O8 == \A t \in Task : (V1[t] = O28) ~> (V1[t] \in O14)

\* -------------------------------------------------------------------
\* Auxiliary definition for the model-checker's symmetry set; it does
\* not affect the observable behavior of the specification.
\* -------------------------------------------------------------------
Symm == Permutations(Task)

=============================================================================
