---------------------------------- MODULE Probe -----------------------------------
(***************************************************************************)
(* Scratch probe kept only as a smoke test of the local Json module.  It   *)
(* is not part of the specification and is not referenced by Solution.     *)
(***************************************************************************)
EXTENDS Naturals, Json

CONSTANT Hosts

VARIABLE x

Init == x = ToJson([h \in Hosts |-> 0])
Next == UNCHANGED x
Spec == Init /\ [][Next]_x

====================================================================================
