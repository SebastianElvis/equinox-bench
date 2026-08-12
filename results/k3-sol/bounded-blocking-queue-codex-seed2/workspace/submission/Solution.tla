------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Producers, Consumers, BufCapacity

ASSUME /\ IsFiniteSet(Producers)
       /\ IsFiniteSet(Consumers)
       /\ Producers # {}
       /\ Consumers # {}
       /\ Producers \cap Consumers = {}
       /\ BufCapacity \in Nat
       /\ BufCapacity > 0

VARIABLES V1, V2

vars == <<V1, V2>>

Threads == Producers \cup Consumers

(* Queue values have the producer type. *)
O2 == V1 \in Seq(Producers)

(* The queue does not exceed its capacity. *)
O3 == Len(V1) <= BufCapacity

(* Only known threads can wait. *)
O4 == V2 \subseteq Threads

(* O11 reports that a thread is running. *)
O11(t) == t \notin V2

(* O6 selects one eligible waiter. It changes only the waiting set. *)
O6(Others) ==
    IF V2 \cap Others = {}
    THEN V2' = V2
    ELSE \E t \in V2 \cap Others : V2' = V2 \ {t}

(* A producer either adds its data or waits because the queue is full. *)
A2(t, d) ==
    /\ t \in Producers
    /\ d \in Producers
    /\ O11(t)
    /\ IF Len(V1) < BufCapacity
          THEN /\ V1' = Append(V1, d)
               /\ O6(Consumers)
          ELSE /\ V1' = V1
               /\ V2' = V2 \cup {t}

(* A consumer either removes the head or waits because the queue is empty. *)
A1(t) ==
    /\ t \in Consumers
    /\ O11(t)
    /\ IF V1 # <<>>
          THEN /\ V1' = Tail(V1)
               /\ O6(Producers)
          ELSE /\ V1' = V1
               /\ V2' = V2 \cup {t}

Init ==
    /\ V1 = <<>>
    /\ V2 = {}

Next ==
    \/ \E p \in Producers : A2(p, p)
    \/ \E c \in Consumers : A1(c)

(* This subaction identifies the operation that notifies thread t. *)
NotifyThread(t) ==
    /\ t \in V2
    /\ \/ /\ t \in Consumers
          /\ \E p \in Producers : A2(p, p)
       \/ /\ t \in Producers
          /\ \E c \in Consumers : A1(c)
    /\ t \notin V2'

ThreadOperation(t) ==
    IF t \in Producers THEN A2(t, t) ELSE A1(t)

(* Every operation for each thread in P recurs. *)
O5(P) == \A t \in P : []<><<ThreadOperation(t)>>_vars

(* The state type and queue bound. *)
O7 == O2 /\ O3 /\ O4

(* At least one known thread is running. *)
O8 == V2 # Threads

(* The documented global safety property. *)
O9 == []O8

(* The documented starvation property. *)
O10 == O5(Producers) /\ O5(Consumers)

(*
 * Weak fairness schedules each queue operation.
 * Strong fairness gives each eligible waiter a notification.
 *)
Spec == Init /\ [][Next]_vars

O1 ==
    /\ Spec
    /\ \A p \in Producers : WF_vars(A2(p, p))
    /\ \A c \in Consumers : WF_vars(A1(c))
    /\ \A t \in Threads : SF_vars(NotifyThread(t))

TypeOK == O7
NoGlobalWait == O8
StarvationFreedom == O10

=============================================================================
