---------------- MODULE Level1 ----------------
EXTENDS FiniteSets

CONSTANT Object
VARIABLES V1, V2

vars == <<V1, V2>>

Unknown == "unknown"
Registered == "registered"
Finalized == "finalized"
States == {Unknown, Registered, Finalized}

UnknownObjects == {o \in Object : V1[o] = Unknown}
RegisteredObjects == {o \in Object : V1[o] = Registered}
FinalizedObjects == {o \in Object : V1[o] = Finalized}

Init ==
    /\ V1 = [o \in Object |-> Unknown]
    /\ V2 = {}

Register(O) ==
    /\ O \subseteq Object
    /\ O # {}
    /\ O \subseteq UnknownObjects
    /\ V1' = [o \in Object |-> IF o \in O THEN Registered ELSE V1[o]]
    /\ UNCHANGED V2

Target(O) ==
    /\ O \subseteq Object
    /\ O # {}
    /\ O \subseteq (RegisteredObjects \cup FinalizedObjects) \ V2
    /\ UNCHANGED V1
    /\ V2' = V2 \cup O

Untarget(O) ==
    /\ O \subseteq Object
    /\ O # {}
    /\ O \subseteq V2
    /\ UNCHANGED V1
    /\ V2' = V2 \ O

Finalize(O) ==
    /\ O \subseteq Object
    /\ O # {}
    /\ O \subseteq RegisteredObjects \cap V2
    /\ V1' = [o \in Object |-> IF o \in O THEN Finalized ELSE V1[o]]
    /\ UNCHANGED V2

AllTargetsFinalized == V2 \subseteq FinalizedObjects

Finish ==
    /\ AllTargetsFinalized
    /\ UNCHANGED vars

Next ==
    \/ \E O \in SUBSET Object :
        \/ Register(O)
        \/ Target(O)
        \/ Untarget(O)
        \/ Finalize(O)
    \/ Finish

Fairness == \A o \in Object : WF_vars(Finalize({o}))

Spec == Init /\ [][Next]_vars /\ Fairness

=================================================
