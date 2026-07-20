------------------------- MODULE SignatureProbe -------------------------
EXTENDS Naturals

CONSTANTS Node, Command

(* --algorithm SignatureProbe {
variables phase = [p \in Node |-> "idle"];

process (Submitter \in {<<"submit", p, c>> : p \in Node, c \in Command}) {
Submit:
  await phase[self[2]] = "idle";
  phase[self[2]] := "preaccepted";
}
} *)
\* BEGIN TRANSLATION (chksum(pcal) = "3aa11d89" /\ chksum(tla) = "6aabcace")
VARIABLES phase, pc

vars == << phase, pc >>

ProcSet == ({<<"submit", p, c>> : p \in Node, c \in Command})

Init == (* Global variables *)
        /\ phase = [p \in Node |-> "idle"]
        /\ pc = [self \in ProcSet |-> "Submit"]

Submit(self) == /\ pc[self] = "Submit"
                /\ phase[self[2]] = "idle"
                /\ phase' = [phase EXCEPT ![self[2]] = "preaccepted"]
                /\ pc' = [pc EXCEPT ![self] = "Done"]

Submitter(self) == Submit(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == (\E self \in {<<"submit", p, c>> : p \in Node, c \in Command}: Submitter(self))
           \/ Terminating

Spec == Init /\ [][Next]_vars

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION 

=======================================================================
