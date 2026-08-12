------------------------------- MODULE Solution -------------------------------
(***************************************************************************)
(* Abstract task lifecycle of a distributed scheduler.                     *)
(*                                                                         *)
(* Task is a denumerable set of task identifiers.  A scheduler operation   *)
(* atomically moves a nonempty set of task identifiers from one lifecycle  *)
(* state to another; there are no messages and no channels at this         *)
(* refinement level.                                                       *)
(*                                                                         *)
(* Lifecycle states: unknown (O33), registered (O28), staged (O30),        *)
(* assigned (O21), processed (O27) and finalized (O25).                    *)
(***************************************************************************)
EXTENDS Naturals, FiniteSets

(***************************************************************************)
(* Task identifiers.  IsDenumerableSet is the denumerability test; the     *)
(* finite evaluation replaces it by IsFiniteSet.                           *)
(***************************************************************************)
CONSTANTS Task, IsDenumerableSet(_)

TP1Assumptions == IsDenumerableSet(Task)

ASSUME TP1Assumptions

VARIABLE V1                 \* the lifecycle state of every task identifier

vars == << V1 >>

(***************************************************************************)
(* The lifecycle states.                                                   *)
(***************************************************************************)
O33 == "unknown"            \* the task identifier has not been registered
O28 == "registered"         \* the task is known to the scheduler
O30 == "staged"             \* the task is ready to be handed out
O21 == "assigned"           \* the task is currently held for processing
O27 == "processed"          \* the task has been processed (or discarded)
O25 == "finalized"          \* the task has been finalized; a stable outcome

(***************************************************************************)
(* The six states this refinement level uses, and some groupings of them.  *)
(***************************************************************************)
O34 == {O33, O28, O30, O21, O27, O25}   \* every allowed lifecycle state
O1  == {O28, O30}                       \* states a discard may bypass from
O3  == {O21, O27}                       \* states that keep the idle step off
O4  == {O28, O30, O21}                  \* states of a task still in flight
O9  == {O27, O25}                       \* states of a task already completed
O12 == {O28, O30, O25}                  \* stable outcomes after registration
O16 == {O25}                            \* terminal states

(***************************************************************************)
(* The set of task identifiers currently in each lifecycle state.          *)
(***************************************************************************)
O39 == {x \in Task : V1[x] = O33}       \* unknown tasks
O15 == {x \in Task : V1[x] = O28}       \* registered tasks
O17 == {x \in Task : V1[x] = O30}       \* staged tasks
O2  == {x \in Task : V1[x] = O21}       \* assigned tasks
O14 == {x \in Task : V1[x] = O27}       \* processed tasks
O11 == {x \in Task : V1[x] = O25}       \* finalized tasks

(***************************************************************************)
(* Derived sets of task identifiers.                                       *)
(***************************************************************************)
O18 == O15 \cup O17 \cup O2             \* tasks in flight
O19 == O14 \cup O11                     \* tasks already completed
O20 == Task \ O39                       \* tasks the scheduler knows about
O22 == O2 \cup O14                      \* tasks that keep the idle step off
O23 == Task \ O11                       \* tasks not finalized yet

(***************************************************************************)
(* The type invariant: V1 maps every task to one of the six states.        *)
(***************************************************************************)
O38 == V1 \in [Task -> O34]

(***************************************************************************)
(* Initially every task identifier is unknown.                             *)
(***************************************************************************)
Init == V1 = [x \in Task |-> O33]

(***************************************************************************)
(* Every operation acts on a nonempty set T of task identifiers, requires  *)
(* each of them to be in the proper source state, and leaves every task    *)
(* outside T unchanged.                                                    *)
(***************************************************************************)
Move(T, from, to) ==                    \* the shape shared by the operations
  /\ T # {}
  /\ \A x \in T : V1[x] \in from
  /\ V1' = [x \in Task |-> IF x \in T THEN to ELSE V1[x]]

A5(T) == Move(T, {O33}, O28)            \* Register: unknown    -> registered
A7(T) == Move(T, {O28}, O30)            \* Stage:    registered -> staged
A2(T) == Move(T, O1, O27)               \* Discard:  registered/staged
                                        \*                      -> processed
A1(T) == Move(T, {O30}, O21)            \* Assign:   staged     -> assigned
A6(T) == Move(T, {O21}, O30)            \* Release:  assigned   -> staged
A4(T) == Move(T, {O21}, O27)            \* Process:  assigned   -> processed
A3(T) == Move(T, {O27}, O25)            \* Finalize: processed  -> finalized

(***************************************************************************)
(* A8 lets the scheduler idle once no task is assigned or processed, so    *)
(* that a run in which nothing else is enabled is not a deadlock.          *)
(***************************************************************************)
A8 == /\ O2 = {}
      /\ O14 = {}
      /\ UNCHANGED vars

Next == \/ \E T \in SUBSET Task :
             \/ A5(T)
             \/ A7(T)
             \/ A2(T)
             \/ A1(T)
             \/ A6(T)
             \/ A4(T)
             \/ A3(T)
        \/ A8

(***************************************************************************)
(* Fairness: every single task that stays assigned often enough is         *)
(* eventually processed, and every processed task is eventually finalized. *)
(***************************************************************************)
O10 == \A x \in Task : /\ SF_vars(A4({x}))
                       /\ WF_vars(A3({x}))

Spec == Init /\ [][Next]_vars /\ O10

(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)

\* Reaching the finalized state is permanent.
O13 == \A x \in Task : [](V1[x] = O25 => [](V1[x] = O25))

\* An assigned task is eventually staged again or processed.
O5 == \A x \in Task : [](V1[x] = O21 => <>(V1[x] \in {O30, O27}))

\* A task that is assigned infinitely often is eventually processed.
O7 == \A x \in Task : ([]<>(V1[x] = O21)) => <>(V1[x] = O27)

\* A processed task is eventually finalized.
O6 == \A x \in Task : [](V1[x] = O27 => <>(V1[x] = O25))

\* Once registered, a task settles in one of three stable outcomes: it stays
\* registered, it stays staged, or it is finalized.
O8 == \A x \in Task : [](V1[x] = O28 => <>[](V1[x] \in O12))

(***************************************************************************)
(* Further invariants relating the sets above.                             *)
(***************************************************************************)
O24 == O39 \cup O18 \cup O19 = Task
O26 == O18 \cap O19 = {}
O29 == O11 \subseteq O19
O31 == \A x \in Task : V1[x] = O25 => x \in O11
O32 == \A x \in Task : V1[x] \in O4 => x \in O18
O35 == O2 \cap O11 = {}
O36 == O20 = O18 \cup O19
O37 == \A x \in Task : V1[x] \notin O3 => x \notin O22
================================================================================
