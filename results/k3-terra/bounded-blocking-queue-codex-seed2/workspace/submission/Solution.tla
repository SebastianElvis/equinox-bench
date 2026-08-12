---------------- MODULE Solution ----------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS BufCapacity, Producers, Consumers

ASSUME /\ BufCapacity \in Nat \ {0}
       /\ Producers # {}
       /\ Consumers # {}
       /\ Producers \cap Consumers = {}

VARIABLES V1, V2

vars == <<V1, V2>>

\* The complete set of threads in the model.
O2 == Producers \cup Consumers

\* The producer and consumer parts of the waiting set.
O3 == V2 \cap Producers
O4 == V2 \cap Consumers

\* Return the waiters that are also in P.
O5(P) == V2 \cap P

\* Update V2 for one notification.  A successful operation removes one
\* eligible waiter when such a waiter exists.  Otherwise it changes none.
O6(Others) ==
    IF O5(Others) = {}
    THEN V2' = V2
    ELSE \E u \in O5(Others) : V2' = V2 \ {u}

\* The queue has room, or has an item.
O7 == Len(V1) < BufCapacity
O8 == Len(V1) > 0

\* A producer either appends its data or waits for room.
A2(t, d) ==
    /\ t \in Producers \ V2
    /\ d \in Producers
    /\ IF O7
       THEN /\ V1' = Append(V1, d)
            /\ O6(Consumers)
       ELSE /\ UNCHANGED V1
            /\ V2' = V2 \cup {t}

\* A consumer either removes the oldest item or waits for an item.
A1(t) ==
    /\ t \in Consumers \ V2
    /\ IF O8
       THEN /\ V1' = Tail(V1)
            /\ O6(Producers)
       ELSE /\ UNCHANGED V1
            /\ V2' = V2 \cup {t}

\* O11(t) is the subaction that wakes t.  It includes the successful
\* operation on the other side of the queue.
O11(t) ==
    \/ /\ t \in Producers
       /\ t \in V2
       /\ \E c \in Consumers :
             /\ A1(c)
             /\ t \notin V2'
    \/ /\ t \in Consumers
       /\ t \in V2
       /\ \E p \in Producers :
             /\ A2(p, p)
             /\ t \notin V2'

Next ==
    \/ \E p \in Producers : A2(p, p)
    \/ \E c \in Consumers : A1(c)

Init ==
    /\ V1 = <<>>
    /\ V2 = {}

\* O1 gives each operation weak fairness.  It gives each individual
\* notification strong fairness, so a waiter cannot be bypassed forever.
O1 ==
    /\ Init
    /\ [][Next]_vars
    /\ \A p \in Producers : WF_vars(A2(p, p))
    /\ \A c \in Consumers : WF_vars(A1(c))
    /\ \A t \in O2 : SF_vars(O11(t))

Spec == O1

TypeOK ==
    /\ V1 \in Seq(Producers)
    /\ Len(V1) <= BufCapacity
    /\ V2 \subseteq O2

NoAllWaiting == ~(O2 \subseteq V2)

\* These names keep the legacy helper surface available to checkers.
O9 == TypeOK
O10 == NoAllWaiting

\* Under O1, every thread takes its queue-operation action infinitely often.
StarvationFree ==
    /\ \A p \in Producers : []<>(A2(p, p))
    /\ \A c \in Consumers : []<>(A1(c))

=============================================================================
