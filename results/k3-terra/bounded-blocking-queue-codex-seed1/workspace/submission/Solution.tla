------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Producers, Consumers, BufCapacity

VARIABLES V1, V2

vars == <<V1, V2>>

Threads == Producers \cup Consumers

ASSUME /\ Producers # {}
       /\ Consumers # {}
       /\ Producers \cap Consumers = {}
       /\ BufCapacity \in Nat \ {0}

\* V1 is the FIFO buffer. V2 is the set of waiting threads.
Init == /\ V1 = <<>>
        /\ V2 = {}

\* The basic state predicates.
O2 == V1 \in Seq(Producers)

O3 == Len(V1) <= BufCapacity

O4 == V2 \subseteq Threads

\* Return the waiting threads that are in P.
O5(P) == V2 \cap P

\* A successful operation wakes one thread in Others when one waits.
O6(Others) ==
    IF O5(Others) = {}
    THEN V2' = V2
    ELSE \E t \in O5(Others) : V2' = V2 \ {t}

\* A thread is running exactly when it is outside V2.
O11(t) == /\ t \in Threads
          /\ t \notin V2
          /\ UNCHANGED V1
          /\ V2' = V2 \cup {t}

\* A producer either appends its identity or waits for buffer space.
A2(t, d) == /\ t \in Producers
            /\ d \in Producers
            /\ t \notin V2
            /\ IF Len(V1) < BufCapacity
                  THEN /\ V1' = Append(V1, d)
                       /\ O6(Consumers)
                  ELSE O11(t)

\* A consumer either removes the oldest element or waits for an element.
A1(t) == /\ t \in Consumers
         /\ t \notin V2
         /\ IF Len(V1) > 0
               THEN /\ V1' = Tail(V1)
                    /\ O6(Producers)
               ELSE O11(t)

Next == \/ \E p \in Producers : A2(p, p)
        \/ \E c \in Consumers : A1(c)

\* These actions identify a notification for one particular waiting thread.
WakeProducer(t) == /\ t \in O5(Producers)
                   /\ \E c \in Consumers :
                         /\ A1(c)
                         /\ t \notin V2'

WakeConsumer(t) == /\ t \in O5(Consumers)
                   /\ \E p \in Producers :
                         /\ A2(p, p)
                         /\ t \notin V2'

\* The remaining legacy predicates state the required safety and progress facts.
O7 == O2 /\ O3

O8 == O4

O9 == ~((Producers \subseteq V2) /\ (Consumers \subseteq V2))

O10 == /\ \A p \in Producers : []<>(A2(p, p))
       /\ \A c \in Consumers : []<>(A1(c))

TypeOK == O7 /\ O8

Safety == TypeOK /\ O9

\* Weak fairness schedules each running operation.
\* Strong fairness selects each waiting thread for a later notification.
O1 == /\ Init
      /\ [][Next]_vars
      /\ \A p \in Producers : WF_vars(A2(p, p))
      /\ \A c \in Consumers : WF_vars(A1(c))
      /\ \A p \in Producers : SF_vars(WakeProducer(p))
      /\ \A c \in Consumers : SF_vars(WakeConsumer(c))

Spec == O1

=============================================================================
