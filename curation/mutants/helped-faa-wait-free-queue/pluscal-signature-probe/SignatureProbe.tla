------------------------- MODULE SignatureProbe -------------------------
EXTENDS Naturals

CONSTANTS Thread, Value

(* --algorithm SignatureProbe {
variables phase = [p \in Thread |-> "idle"];

process (Enqueuer \in {<<"enqueue", p, v>> :
                         p \in Thread, v \in Value}) {
BeginEnqueue:
  await phase[self[2]] = "idle";
  phase[self[2]] := "reserving";
}
} *)
\* BEGIN TRANSLATION (chksum(pcal) = "28291004" /\ chksum(tla) = "9e698ba3")
VARIABLES phase, pc

vars == << phase, pc >>

ProcSet == ({<<"enqueue", p, v>> :
               p \in Thread, v \in Value})

Init == (* Global variables *)
        /\ phase = [p \in Thread |-> "idle"]
        /\ pc = [self \in ProcSet |-> "BeginEnqueue"]

BeginEnqueue(self) == /\ pc[self] = "BeginEnqueue"
                      /\ phase[self[2]] = "idle"
                      /\ phase' = [phase EXCEPT ![self[2]] = "reserving"]
                      /\ pc' = [pc EXCEPT ![self] = "Done"]

Enqueuer(self) == BeginEnqueue(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == (\E self \in {<<"enqueue", p, v>> :
                        p \in Thread, v \in Value}: Enqueuer(self))
           \/ Terminating

Spec == Init /\ [][Next]_vars

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION 

=======================================================================
