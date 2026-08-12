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

(* O11 is true when thread t is running. *)
O11(t) == t \notin V2

(* O6 wakes one eligible thread. It changes no waiter when none is eligible. *)
O6(Others) ==
    IF V2 \cap Others = {}
    THEN V2' = V2
    ELSE \E t \in V2 \cap Others : V2' = V2 \ {t}

(* A producer operation adds its data or blocks the producer. *)
A2(t, d) ==
    /\ O11(t)
    /\ IF Len(V1) < BufCapacity
          THEN /\ V1' = Append(V1, d)
               /\ O6(Consumers)
          ELSE /\ V1' = V1
               /\ V2' = V2 \cup {t}

(* A consumer operation removes the oldest data or blocks the consumer. *)
A1(t) ==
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

Spec == Init /\ [][Next]_vars

(* These actions identify a successful notification of one target thread. *)
NotifyProducer(p) ==
    /\ p \in V2
    /\ \E c \in Consumers :
          /\ V1 # <<>>
          /\ A1(c)
          /\ p \notin V2'

NotifyConsumer(c) ==
    /\ c \in V2
    /\ \E p \in Producers :
          /\ Len(V1) < BufCapacity
          /\ A2(p, p)
          /\ c \notin V2'

(* O1 adds operation scheduling and notification fairness to Spec. *)
O1 ==
    /\ Spec
    /\ \A p \in Producers : WF_vars(A2(p, p))
    /\ \A c \in Consumers : WF_vars(A1(c))
    /\ \A p \in Producers : SF_vars(NotifyProducer(p))
    /\ \A c \in Consumers : SF_vars(NotifyConsumer(c))

(* The legacy property operators expose each documented state condition. *)
O2 == V1 \in Seq(Producers)

O3 == Len(V1) <= BufCapacity

O4 == V2 \subseteq Threads

(* O5 requires each operation for the selected threads to recur. *)
O5(P) ==
    /\ \A p \in P \cap Producers : []<>(<<A2(p, p)>>_vars)
    /\ \A c \in P \cap Consumers : []<>(<<A1(c)>>_vars)

O7 == O2 /\ O3 /\ O4

O8 == ~(Threads \subseteq V2)

O9 == O7 /\ O8

O10 == O5(Threads)

=============================================================================
