---------------------------------- MODULE Probe ----------------------------------
(* Scratch module: local sanity probes, not part of the submission. *)
EXTENDS Solution

(* Should be VIOLATED: some correct process must be able to accept. *)
NoAccept == \A i \in V1 : V3[i] /= "AC"

(* Should be VIOLATED: every local reaction must be coverable. *)
NoEcho == V5 = {}

(* Should be VIOLATED: a process must be able to accept straight from V0/V1
   (rule O19) and after echoing (rule O20). *)
NoRelayEcho == \A i \in V1 : (V3[i] = "SE" => << i, "ECHO" >> \in V5)

(* Spec without fairness: correctness must then FAIL. *)
SpecNoFair == Init /\ [][Next]_O7

===================================================================================
