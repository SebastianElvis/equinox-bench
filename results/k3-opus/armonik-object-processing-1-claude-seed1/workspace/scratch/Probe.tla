-------------------------------- MODULE Probe --------------------------------
(* Scratch probe: the Solution transitions without the fairness conjunct,   *)
(* used to confirm that O5 is what makes O3 and O4 hold.                    *)
EXTENDS FiniteSets, Naturals

CONSTANTS Object, IsDenumerableSet(_)

VARIABLES V1, V2

vars == <<V1, V2>>

O12 == "unknown"
O11 == "registered"
O9  == "finalized"

O8 == {O12, O11, O9}

O6  == {o \in Object : V1[o] = O9}
O1  == V2 \subseteq O6

Init == /\ V1 = [o \in Object |-> O12]
        /\ V2 = {}

A2(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] = O12
         /\ V1' = [o \in Object |-> IF o \in O THEN O11 ELSE V1[o]]
         /\ UNCHANGED V2

A3(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] \in {O11, O9}
         /\ V2' = V2 \cup O
         /\ UNCHANGED V1

A5(O) == /\ O # {}
         /\ O \subseteq V2
         /\ V2' = V2 \ O
         /\ UNCHANGED V1

A1(O) == /\ O # {}
         /\ O \subseteq Object
         /\ \A o \in O : V1[o] = O11
         /\ V1' = [o \in Object |-> IF o \in O THEN O9 ELSE V1[o]]
         /\ UNCHANGED V2

A4 == /\ O1
      /\ UNCHANGED vars

Next == \/ \E O \in SUBSET Object : \/ A2(O)
                                    \/ A3(O)
                                    \/ A5(O)
                                    \/ A1(O)
        \/ A4

SpecNoFair == Init /\ [][Next]_vars

O3 == \A o \in Object : <>[](o \in V2) => <>(V1[o] = O9)
O4 == \A o \in Object : (o \in V2) ~> (V1[o] = O9 \/ o \notin V2)

(* Positive-reachability probes, checked as negated invariants. *)
NotAllFinalized  == ~(\A o \in Object : V1[o] = O9)
NotFinalizedTargeted == ~(\E o \in Object : o \in V2 /\ V1[o] = O9)
NotUntargetAfterReg == ~(\E o \in Object : V1[o] = O11 /\ V2 = {} /\ O6 # {})
==============================================================================
