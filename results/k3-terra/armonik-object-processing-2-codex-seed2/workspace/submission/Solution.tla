----------------------------- MODULE Solution -----------------------------
EXTENDS FiniteSets

CONSTANTS Object, IsDenumerableSet(_)

\* Object must have a countable collection of members.
OP2Assumptions == IsDenumerableSet(Object)
ASSUME OP2Assumptions

\* These are the four level-2 object states.
O10 == "unknown"
O9  == "registered"
O6  == "completed"
O5  == "aborted"

\* O11 is the single final state in the level-1 model.
O11 == "finalized"

VARIABLES V1, V2

vars == <<V1, V2>>

\* The state partitions of Object.
O19 == {o \in Object : V1[o] = O10}
O17 == {o \in Object : V1[o] = O9}
O2  == {o \in Object : V1[o] = O6}
O1  == {o \in Object : V1[o] = O5}

O18 == /\ V1 \in [Object -> {O10, O9, O6, O5}]
       /\ V2 \subseteq Object

Init == /\ V1 = [o \in Object |-> O10]
        /\ V2 = {}

\* Register a nonempty set of unknown objects.
A3(O) == /\ O # {}
         /\ O \subseteq O19
         /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
         /\ UNCHANGED V2

\* Add a nonempty set of known objects to the current target set.
A4(O) == /\ O # {}
         /\ O \subseteq (O17 \cup O2 \cup O1)
         /\ UNCHANGED V1
         /\ V2' = V2 \cup O

\* Remove a nonempty set of current targets.
A6(O) == /\ O # {}
         /\ O \subseteq V2
         /\ UNCHANGED V1
         /\ V2' = V2 \ O

\* Complete a nonempty set of registered objects.
A2(O) == /\ O # {}
         /\ O \subseteq O17
         /\ V1' = [o \in Object |-> IF o \in O THEN O6 ELSE V1[o]]
         /\ UNCHANGED V2

\* Abort a nonempty set of registered objects.
A1(O) == /\ O # {}
         /\ O \subseteq O17
         /\ V1' = [o \in Object |-> IF o \in O THEN O5 ELSE V1[o]]
         /\ UNCHANGED V2

\* A request can finish after every current target has a final outcome.
A5 == /\ V2 \subseteq (O2 \cup O1)
      /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object :
              \/ A3(O)
              \/ A4(O)
              \/ A6(O)
              \/ A2(O)
              \/ A1(O)
        \/ A5

\* O4 is the level-1 view of the level-2 state function.
O4 == [o \in Object |->
          IF V1[o] \in {O6, O5} THEN O11 ELSE V1[o]]

\* O20 is the complete level-1 state tuple.
O20 == <<O4, V2>>

\* The following operators give the level-1 lifecycle on the projected state.
O7 == /\ O4 = [o \in Object |-> O10]
      /\ V2 = {}

O8(O) == /\ O # {}
         /\ O \subseteq {o \in Object : O4[o] = O10}
         /\ O4' = [o \in Object |-> IF o \in O THEN O9 ELSE O4[o]]
         /\ UNCHANGED V2

O12(O) == /\ O # {}
          /\ O \subseteq {o \in Object : O4[o] \in {O9, O11}}
          /\ UNCHANGED O4
          /\ V2' = V2 \cup O

O13(O) == /\ O # {}
          /\ O \subseteq V2
          /\ UNCHANGED O4
          /\ V2' = V2 \ O

O15(O) == /\ O # {}
          /\ O \subseteq {o \in Object : O4[o] = O9}
          /\ O4' = [o \in Object |-> IF o \in O THEN O11 ELSE O4[o]]
          /\ UNCHANGED V2

\* This is the exact level-1 specification over the projected variables.
O3 == /\ O7
      /\ [] [\/ \E O \in SUBSET Object :
                    \/ O8(O)
                    \/ O12(O)
                    \/ O13(O)
                    \/ O15(O)
             \/ A5]_O20
      /\ \A o \in Object : WF_O20(O15({o}) /\ o \in V2)

\* Final outcomes cannot change.
O14 == [] (\A o \in Object :
              /\ (V1[o] = O6) => [] (V1[o] = O6)
              /\ (V1[o] = O5) => [] (V1[o] = O5))

\* The projected behavior meets the level-1 specification.
O16 == O3

Spec == /\ Init
        /\ [][Next]_vars
        /\ \A o \in Object :
             /\ WF_vars(A2({o}) /\ o \in V2)
             /\ WF_vars(A1({o}) /\ o \in V2)

=============================================================================
