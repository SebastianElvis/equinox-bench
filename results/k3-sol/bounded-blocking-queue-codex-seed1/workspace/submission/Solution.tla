------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences

CONSTANTS Producers, Consumers, BufCapacity

ASSUME /\ Producers # {}
       /\ Consumers # {}
       /\ Producers \cap Consumers = {}
       /\ BufCapacity \in Nat \ {0}

VARIABLES V1, V2

vars == <<V1, V2>>
Threads == Producers \cup Consumers

(* Notify one eligible process. Do nothing if no process is eligible. *)
O6(Others) ==
    IF V2 \cap Others = {}
    THEN UNCHANGED V2
    ELSE \E other \in V2 \cap Others : V2' = V2 \ {other}

(* A process is running exactly when it is not waiting. *)
O11(t) == t \notin V2

(* A running producer either adds data or waits for free space. *)
A2(t, d) ==
    /\ O11(t)
    /\ IF Len(V1) < BufCapacity
          THEN /\ V1' = Append(V1, d)
               /\ O6(Consumers)
          ELSE /\ UNCHANGED V1
               /\ V2' = V2 \cup {t}

(* A running consumer either removes the head or waits for data. *)
A1(t) ==
    /\ O11(t)
    /\ IF V1 # <<>>
          THEN /\ V1' = Tail(V1)
               /\ O6(Producers)
          ELSE /\ UNCHANGED V1
               /\ V2' = V2 \cup {t}

Init ==
    /\ V1 = <<>>
    /\ V2 = {}

Next ==
    \/ \E p \in Producers : A2(p, p)
    \/ \E c \in Consumers : A1(c)

Spec == Init /\ [][Next]_vars

(* This action records the notification of one specified waiter. *)
Notifies(t) ==
    /\ t \in V2
    /\ IF t \in Producers
          THEN \E c \in Consumers : A1(c)
          ELSE \E p \in Producers : A2(p, p)
    /\ t \notin V2'

(* The fair specification is the source checker entry point. *)
O1 ==
    /\ Spec
    /\ \A p \in Producers : WF_vars(A2(p, p))
    /\ \A c \in Consumers : WF_vars(A1(c))
    /\ \A t \in Threads : SF_vars(Notifies(t))

(* The queue contains only producer values. *)
O2 == V1 \in Seq(Producers)

(* The queue does not exceed its capacity. *)
O3 == Len(V1) <= BufCapacity

(* Every waiter is a known process. *)
O4 == V2 \subseteq Threads

(* Collect the queue and waiter type rules. *)
O7 == O2 /\ O3 /\ O4

(* At least one process is running. *)
O8 == V2 # Threads

(* Collect all safety rules. *)
O9 == O7 /\ O8

(* A process operation recurs. *)
O5(P) ==
    IF P \in Producers
    THEN []<>(<<A2(P, P)>>_vars)
    ELSE []<>(<<A1(P)>>_vars)

(* Every producer and consumer operation recurs. *)
O10 == \A t \in Threads : O5(t)

=============================================================================
