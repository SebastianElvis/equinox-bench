------------------------------- MODULE Probe -------------------------------
(* Scratch module left over from a tool probe; not part of the submission. *)
VARIABLE x

Init == x = 0
Next == UNCHANGED x
Spec == Init /\ [][Next]_x
=============================================================================
