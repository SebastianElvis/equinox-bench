-------------------------------- MODULE Solution --------------------------------
(***************************************************************************)
(* Abstract task lifecycle of a distributed scheduler.                     *)
(*                                                                         *)
(* Task is a denumerable set of task identifiers.  A scheduler operation    *)
(* atomically moves a nonempty set of task identifiers from one lifecycle   *)
(* state to another; every task outside the argument keeps its state.       *)
(*                                                                         *)
(* Lifecycle states at this refinement level:                              *)
(*   O33 unknown, O28 registered, O30 staged, O21 assigned, O27 processed,  *)
(*   O25 finalized.                                                        *)
(***************************************************************************)
EXTENDS FiniteSets

CONSTANTS Task,               \* denumerable set of task identifiers
          IsDenumerableSet(_) \* replaced by IsFiniteSet in finite models

TP1Assumptions == IsDenumerableSet(Task)

ASSUME TP1Assumptions

VARIABLE V1                   \* V1[t] is the lifecycle state of task t

vars == <<V1>>

(***************************************************************************)
(* The lifecycle states.                                                   *)
(***************************************************************************)
O33 == "unknown"              \* not yet known to the scheduler
O28 == "registered"           \* known, not yet staged
O30 == "staged"               \* ready to be assigned
O21 == "assigned"             \* handed out for processing
O27 == "processed"            \* work is done, awaiting finalization
O25 == "finalized"            \* terminal state

(***************************************************************************)
(* The set of tasks currently in each lifecycle state.                     *)
(***************************************************************************)
O39 == {t \in Task : V1[t] = O33}   \* unknown tasks
O15 == {t \in Task : V1[t] = O28}   \* registered tasks
O17 == {t \in Task : V1[t] = O30}   \* staged tasks
O2  == {t \in Task : V1[t] = O21}   \* assigned tasks
O14 == {t \in Task : V1[t] = O27}   \* processed tasks
O11 == {t \in Task : V1[t] = O25}   \* finalized tasks

O38 == V1 \in [Task -> {O33, O28, O30, O21, O27, O25}]

Init == V1 = [t \in Task |-> O33]

(***************************************************************************)
(* Moving the nonempty set T of tasks to lifecycle state s, leaving every   *)
(* other task unchanged.                                                   *)
(***************************************************************************)
Move(T, s) == V1' = [t \in Task |-> IF t \in T THEN s ELSE V1[t]]

(***************************************************************************)
(* Lifecycle actions.  Each one acts on a nonempty set of tasks that are    *)
(* all in an admissible source state.                                      *)
(***************************************************************************)
A5(T) == /\ T # {}                  \* register: unknown -> registered
         /\ T \subseteq O39
         /\ Move(T, O28)

A7(T) == /\ T # {}                  \* stage: registered -> staged
         /\ T \subseteq O15
         /\ Move(T, O30)

A2(T) == /\ T # {}                  \* discard: registered/staged -> processed
         /\ T \subseteq (O15 \cup O17)
         /\ Move(T, O27)

A1(T) == /\ T # {}                  \* assign: staged -> assigned
         /\ T \subseteq O17
         /\ Move(T, O21)

A6(T) == /\ T # {}                  \* release: assigned -> staged
         /\ T \subseteq O2
         /\ Move(T, O30)

A4(T) == /\ T # {}                  \* process: assigned -> processed
         /\ T \subseteq O2
         /\ Move(T, O27)

A3(T) == /\ T # {}                  \* finalize: processed -> finalized
         /\ T \subseteq O14
         /\ Move(T, O25)

(***************************************************************************)
(* An unchanged step, enabled when no task is assigned or processed.        *)
(***************************************************************************)
A8 == /\ O2 = {}
      /\ O14 = {}
      /\ UNCHANGED vars

Next == \/ \E T \in SUBSET Task : \/ A5(T)
                                  \/ A7(T)
                                  \/ A2(T)
                                  \/ A1(T)
                                  \/ A6(T)
                                  \/ A4(T)
                                  \/ A3(T)
        \/ A8

(***************************************************************************)
(* Fairness: strong fairness for processing each single task, weak          *)
(* fairness for finalizing each single task.                               *)
(***************************************************************************)
O10 == \A t \in Task : /\ SF_vars(A4({t}))
                       /\ WF_vars(A3({t}))

Spec == Init /\ [][Next]_vars /\ O10

(***************************************************************************)
(* Properties.                                                             *)
(***************************************************************************)
\* Finalization is permanent.
O13 == \A t \in Task : [](V1[t] = O25 => [](V1[t] = O25))

\* An assigned task is eventually released or processed.
O5 == \A t \in Task : [](V1[t] = O21 => <>(V1[t] = O30 \/ V1[t] = O27))

\* A task that is assigned infinitely often is eventually processed.
O7 == \A t \in Task : []<>(V1[t] = O21) => <>(V1[t] = O27)

\* A processed task is eventually finalized.
O6 == \A t \in Task : [](V1[t] = O27 => <>(V1[t] = O25))

\* Once registered, a task stays registered forever, ends up staged forever,
\* or reaches the terminal finalized state.
O8 == \A t \in Task :
        [](V1[t] = O28 => \/ [](V1[t] = O28)
                          \/ <>[](V1[t] = O30)
                          \/ <>[](V1[t] = O25))
================================================================================
