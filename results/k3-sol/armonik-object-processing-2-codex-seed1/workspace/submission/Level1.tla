----------------------------- MODULE Level1 -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANT Object

VARIABLES V1, V2

vars == <<V1, V2>>

Unknown == "O10"
Registered == "O9"
Finalized == "O6"

UnknownObjects == {o \in Object : V1[o] = Unknown}
RegisteredObjects == {o \in Object : V1[o] = Registered}
FinalizedObjects == {o \in Object : V1[o] = Finalized}

TypeOK ==
    /\ V1 \in [Object -> {Unknown, Registered, Finalized}]
    /\ V2 \subseteq Object

Init ==
    /\ V1 = [o \in Object |-> Unknown]
    /\ V2 = {}

Register(O) ==
    /\ O \subseteq UnknownObjects
    /\ O # {}
    /\ V1' = [o \in Object |-> IF o \in O THEN Registered ELSE V1[o]]
    /\ UNCHANGED V2

Target(O) ==
    /\ O \subseteq RegisteredObjects \cup FinalizedObjects
    /\ O # {}
    /\ V2' = V2 \cup O
    /\ UNCHANGED V1

Untarget(O) ==
    /\ O \subseteq V2
    /\ O # {}
    /\ V2' = V2 \ O
    /\ UNCHANGED V1

Finalize(O) ==
    /\ O \subseteq RegisteredObjects
    /\ O # {}
    /\ V1' = [o \in Object |-> IF o \in O THEN Finalized ELSE V1[o]]
    /\ UNCHANGED V2

Ready ==
    /\ V2 \subseteq FinalizedObjects
    /\ UNCHANGED vars

Next ==
    \/ \E O \in SUBSET Object : Register(O)
    \/ \E O \in SUBSET Object : Target(O)
    \/ \E O \in SUBSET Object : Untarget(O)
    \/ \E O \in SUBSET Object : Finalize(O)
    \/ Ready

Fairness ==
    \A o \in Object : WF_vars(Finalize({o}) /\ o \in V2)

Spec == Init /\ [][Next]_vars /\ Fairness

=============================================================================
