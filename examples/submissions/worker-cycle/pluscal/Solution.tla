---------------------------- MODULE Solution ----------------------------
EXTENDS TLC
CONSTANT Proc

(* --algorithm WorkerCycle {
variables phase = [p \in Proc |-> "idle"];

fair process (Worker \in Proc) {
  Start:
    while (TRUE) {
      phase[self] := "ready";
  Finish:
      phase[self] := "done";
  Reset:
      phase[self] := "idle";
    };
}
} *)

\* BEGIN TRANSLATION
VARIABLES phase, pc

vars == << phase, pc >>

ProcSet == (Proc)

Init == (* Global variables *)
        /\ phase = [p \in Proc |-> "idle"]
        /\ pc = [self \in ProcSet |-> "Start"]

Start(self) == /\ pc[self] = "Start"
               /\ phase' = [phase EXCEPT ![self] = "ready"]
               /\ pc' = [pc EXCEPT ![self] = "Finish"]

Finish(self) == /\ pc[self] = "Finish"
                /\ phase' = [phase EXCEPT ![self] = "done"]
                /\ pc' = [pc EXCEPT ![self] = "Reset"]

Reset(self) == /\ pc[self] = "Reset"
               /\ phase' = [phase EXCEPT ![self] = "idle"]
               /\ pc' = [pc EXCEPT ![self] = "Start"]

Worker(self) == Start(self) \/ Finish(self) \/ Reset(self)

Next == (\E self \in Proc: Worker(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Proc : WF_vars(Worker(self))

\* END TRANSLATION

TypeOK == phase \in [Proc -> {"idle", "ready", "done"}]
Safety == TypeOK
Liveness == \A p \in Proc : (phase[p] = "ready") ~> (phase[p] = "done")
=============================================================================
