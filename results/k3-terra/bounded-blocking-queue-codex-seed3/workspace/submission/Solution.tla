------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Producers, Consumers, BufCapacity

VARIABLES V1, V2

vars == <<V1, V2>>

O2 == Producers \cap Consumers = {}

O3 == Producers # {}

O4 == Consumers # {}

ASSUME
    /\ O2
    /\ O3
    /\ O4
    /\ BufCapacity \in Nat \ {0}

O5(P) ==
    IF V2 \cap P = {}
    THEN UNCHANGED V2
    ELSE O6(P)

O6(Others) ==
    \E t \in V2 \cap Others :
        V2' = V2 \ {t}

O7 == V1 \in Seq(Producers)

O8 == V2 \subseteq Producers \cup Consumers

O9 == Len(V1) <= BufCapacity

O10 == ~(Producers \cup Consumers \subseteq V2)

O11(t) == V2' = V2 \cup {t}

Init ==
    /\ V1 = <<>>
    /\ V2 = {}

A2(t, d) ==
    /\ t \in Producers
    /\ d \in Producers
    /\ t \notin V2
    /\ IF Len(V1) < BufCapacity
       THEN /\ V1' = Append(V1, d)
            /\ O5(Consumers)
       ELSE /\ UNCHANGED V1
            /\ O11(t)

A1(t) ==
    /\ t \in Consumers
    /\ t \notin V2
    /\ IF V1 # <<>>
       THEN /\ V1' = Tail(V1)
            /\ O5(Producers)
       ELSE /\ UNCHANGED V1
            /\ O11(t)

Next ==
    \/ \E p \in Producers : A2(p, p)
    \/ \E c \in Consumers : A1(c)

TypeOK ==
    /\ O2
    /\ O3
    /\ O4
    /\ BufCapacity \in Nat \ {0}
    /\ O7
    /\ O8

Bounded == O9

NoAllWaiting == O10

StarvationFree ==
    /\ \A p \in Producers : []<>(A2(p, p))
    /\ \A c \in Consumers : []<>(A1(c))

O1 ==
    /\ Init
    /\ [][Next]_vars
    /\ \A p \in Producers : WF_vars(A2(p, p))
    /\ \A c \in Consumers : WF_vars(A1(c))
    /\ \A p \in Producers : SF_vars(O6({p}))
    /\ \A c \in Consumers : SF_vars(O6({c}))

Spec == O1

=============================================================================
