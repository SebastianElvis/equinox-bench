------------------------------ MODULE Level1 ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANT Object

VARIABLES V1, V2

vars == <<V1, V2>>

Unknown == "unknown"
Registered == "registered"
Finalized == "finalized"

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
    /\ O # {}
    /\ O \subseteq UnknownObjects
    /\ V1' = [o \in Object |-> IF o \in O THEN Registered ELSE V1[o]]
    /\ UNCHANGED V2

Target(O) ==
    /\ O # {}
    /\ O \subseteq (RegisteredObjects \cup FinalizedObjects)
    /\ V2' = V2 \cup O
    /\ UNCHANGED V1

Untarget(O) ==
    /\ O # {}
    /\ O \subseteq V2
    /\ V2' = V2 \ O
    /\ UNCHANGED V1

Finalize(O) ==
    /\ O # {}
    /\ O \subseteq RegisteredObjects
    /\ V1' = [o \in Object |-> IF o \in O THEN Finalized ELSE V1[o]]
    /\ UNCHANGED V2

Finish ==
    /\ V2 \subseteq FinalizedObjects
    /\ UNCHANGED vars

Next ==
    \/ (\E O \in SUBSET Object :
          Register(O) \/ Target(O) \/ Untarget(O) \/ Finalize(O))
    \/ Finish

Fairness ==
    \A o \in Object : WF_vars(Finalize({o}) /\ o \in V2)

Spec == Init /\ [][Next]_vars /\ Fairness

=============================================================================
