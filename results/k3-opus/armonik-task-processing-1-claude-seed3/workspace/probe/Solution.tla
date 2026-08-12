------------------------------ MODULE Solution ------------------------------
(***************************************************************************)
(* Abstract task lifecycle of a distributed scheduler.                     *)
(*                                                                         *)
(* Task is a denumerable set of task identifiers.  The scheduler moves     *)
(* nonempty sets of tasks atomically from one lifecycle state to the next: *)
(*                                                                         *)
(*   unknown -> registered -> staged -> assigned -> processed -> finalized *)
(*                                                                         *)
(* with a release step (assigned -> staged) and an abstract discard        *)
(* bypass (registered or staged -> processed).                             *)
(***************************************************************************)
EXTENDS FiniteSets

CONSTANTS Task,             \* the (denumerable) set of task identifiers
          IsDenumerableSet(_)

VARIABLE V1                 \* V1[t] is the lifecycle state of task t

vars == << V1 >>

TP1Assumptions == IsDenumerableSet(Task)

ASSUME TP1Assumptions

(***************************************************************************)
(* The lifecycle states used at this refinement level.                     *)
(***************************************************************************)
O33 == "unknown"            \* the task is not known to the scheduler
O28 == "registered"         \* the task has been registered
O30 == "staged"             \* the task is staged, waiting to be assigned
O21 == "assigned"           \* the task is assigned for processing
O27 == "processed"          \* the task has been processed
O25 == "finalized"          \* the task is finalized: a permanent state

(***************************************************************************)
(* State sets.                                                             *)
(***************************************************************************)
O39 == {O33, O28, O30, O21, O27, O25}   \* all lifecycle states
O15 == {O28, O30}                       \* states a task may be discarded from
O17 == {O21, O27}                       \* states with outstanding work
O2  == {O30, O27}                       \* outcomes of an assigned task
O14 == {O28, O30, O25}                  \* stable outcomes after registration
O11 == {O28, O30, O21, O27}             \* in-flight states

(***************************************************************************)
(* Type correctness.                                                       *)
(***************************************************************************)
O38 == V1 \in [Task -> O39]

Init == V1 = [t \in Task |-> O33]

(***************************************************************************)
(* Every lifecycle action moves a nonempty set T of task identifiers from  *)
(* one of the states in Src to the state dst, leaving every task outside T *)
(* unchanged.                                                              *)
(***************************************************************************)
Move(T, Src, dst) ==
    /\ T \subseteq Task
    /\ T # {}
    /\ \A t \in T : V1[t] \in Src
    /\ V1' = [t \in Task |-> IF t \in T THEN dst ELSE V1[t]]

A5(T) == Move(T, {O33}, O28)        \* register: unknown          -> registered
A7(T) == Move(T, {O28}, O30)        \* stage:    registered       -> staged
A2(T) == Move(T, O15,   O27)        \* discard:  registered/staged-> processed
A1(T) == Move(T, {O30}, O21)        \* assign:   staged           -> assigned
A6(T) == Move(T, {O21}, O30)        \* release:  assigned         -> staged
A4(T) == Move(T, {O21}, O27)        \* process:  assigned         -> processed
A3(T) == Move(T, {O27}, O25)        \* finalize: processed        -> finalized

(***************************************************************************)
(* A stuttering step, enabled when no task is assigned or processed, so    *)
(* that a behaviour may halt once no processing obligation is outstanding. *)
(***************************************************************************)
A8 ==
    /\ \A t \in Task : V1[t] \notin O17
    /\ UNCHANGED vars

Next ==
    \/ \E T \in SUBSET Task :
          \/ A5(T)
          \/ A7(T)
          \/ A2(T)
          \/ A1(T)
          \/ A6(T)
          \/ A4(T)
          \/ A3(T)
    \/ A8

(***************************************************************************)
(* Fairness: strong fairness on processing a single task, weak fairness on *)
(* finalizing a single task.                                               *)
(***************************************************************************)
O10 == \A t \in Task : /\ SF_vars(A4({t}))
                       /\ WF_vars(A3({t}))

Spec == Init /\ [][Next]_vars /\ O10

(***************************************************************************)
(* Temporal properties.                                                    *)
(***************************************************************************)
\* Finalization is permanent.
O13 == \A t \in Task : [](V1[t] = O25 => [](V1[t] = O25))

\* An assigned task is eventually staged again or processed.
O5 == \A t \in Task : (V1[t] = O21) ~> (V1[t] \in O2)

\* A task that is assigned infinitely often is eventually processed.
O7 == \A t \in Task : ([]<>(V1[t] = O21)) => <>(V1[t] = O27)

\* A processed task is eventually finalized.
O6 == \A t \in Task : (V1[t] = O27) ~> (V1[t] = O25)

\* After registration a task ends up permanently registered, permanently
\* staged, or permanently finalized.
O8 == \A t \in Task :
         (V1[t] = O28) ~> ( \/ [](V1[t] = O28)
                            \/ [](V1[t] = O30)
                            \/ [](V1[t] = O25) )

(***************************************************************************)
(* Names reserved for lifecycle states and state sets of other refinement  *)
(* levels.  They are not used by Init, Next, Spec, or the properties       *)
(* above, and therefore do not affect the visible behaviour.               *)
(***************************************************************************)
O1  == {O33}
O3  == {O33, O28}
O4  == {O33, O28, O30}
O9  == {O21}
O12 == {O27}
O16 == {O25}
O18 == {O30, O21}
O19 == {O27, O25}
O20 == {O30, O21, O27}

O22 == "blocked"
O23 == "created"
O24 == "enqueued"
O26 == "pending"
O29 == "released"
O31 == "submitted"
O32 == "terminated"
O34 == "unregistered"
O35 == "unstaged"
O36 == "waiting"
O37 == "withdrawn"
=============================================================================
