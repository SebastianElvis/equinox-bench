---------------------------- MODULE Solution ----------------------------
EXTENDS FiniteSets

CONSTANT Proc

Requesters == {"request"} \X Proc
Enterers == {"enter"} \X Proc
Exiters == {"exit"} \X Proc
Passers == {"pass"} \X Proc

(* --algorithm TransferableTokenMutex {
variables phase = [p \in Proc |-> "idle"],
          token \in Proc,
          candidateTag = 0;

process (Requester \in Requesters) {
RequestLoop:
  while (TRUE) {
    await phase[self[2]] = "idle";
    phase[self[2]] := "waiting";
  };
}

fair process (Enterer \in Enterers) {
EnterLoop:
  while (TRUE) {
    await phase[self[2]] = "waiting" /\ token = self[2];
    phase[self[2]] := "critical";
  };
}

fair process (Exiter \in Exiters) {
ExitLoop:
  while (TRUE) {
    await phase[self[2]] = "critical";
    phase[self[2]] := "idle";
  };
}

fair+ process (Passer \in Passers) {
PassLoop:
  while (TRUE) {
    with (q \in Proc \ {self[2]}) {
      await phase[self[2]] = "idle" /\ token = self[2];
      token := q;
    };
  };
}
} *)
\* BEGIN TRANSLATION
VARIABLES phase, token, candidateTag

vars == << phase, token, candidateTag >>

ProcSet == (Requesters) \cup (Enterers) \cup (Exiters) \cup (Passers)

Init == (* Global variables *)
        /\ phase = [p \in Proc |-> "idle"]
        /\ token \in Proc
        /\ candidateTag = 0

Requester(self) == /\ phase[self[2]] = "idle"
                   /\ phase' = [phase EXCEPT ![self[2]] = "waiting"]
                   /\ UNCHANGED << token, candidateTag >>

Enterer(self) == /\ phase[self[2]] = "waiting" /\ token = self[2]
                 /\ phase' = [phase EXCEPT ![self[2]] = "critical"]
                 /\ UNCHANGED << token, candidateTag >>

Exiter(self) == /\ phase[self[2]] = "critical"
                /\ phase' = [phase EXCEPT ![self[2]] = "idle"]
                /\ UNCHANGED << token, candidateTag >>

Passer(self) == /\ \E q \in Proc \ {self[2]}:
                     /\ phase[self[2]] = "idle" /\ token = self[2]
                     /\ token' = q
                /\ UNCHANGED << phase, candidateTag >>

Next == (\E self \in Requesters: Requester(self))
           \/ (\E self \in Enterers: Enterer(self))
           \/ (\E self \in Exiters: Exiter(self))
           \/ (\E self \in Passers: Passer(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Enterers : WF_vars(Enterer(self))
        /\ \A self \in Exiters : WF_vars(Exiter(self))
        /\ \A self \in Passers : SF_vars(Passer(self))

\* END TRANSLATION

Request(p) ==
    /\ p \in Proc
    /\ phase[p] = "idle"
    /\ phase' = [phase EXCEPT ![p] = "waiting"]
    /\ UNCHANGED <<token, candidateTag>>

Enter(p) ==
    /\ p \in Proc
    /\ phase[p] = "waiting"
    /\ token = p
    /\ phase' = [phase EXCEPT ![p] = "critical"]
    /\ UNCHANGED <<token, candidateTag>>

Exit(p) ==
    /\ p \in Proc
    /\ phase[p] = "critical"
    /\ phase' = [phase EXCEPT ![p] = "idle"]
    /\ UNCHANGED <<token, candidateTag>>

Pass(p) ==
    /\ p \in Proc
    /\ phase[p] = "idle"
    /\ token = p
    /\ token' \in Proc \ {p}
    /\ UNCHANGED <<phase, candidateTag>>

TypeOK ==
    /\ phase \in [Proc -> {"idle", "waiting", "critical"}]
    /\ token \in Proc
    /\ candidateTag = 0

Safety ==
    /\ \A p, q \in Proc :
          (phase[p] = "critical" /\ phase[q] = "critical") => p = q
    /\ \A p \in Proc : phase[p] = "critical" => token = p

Liveness ==
    \A p \in Proc : (phase[p] = "waiting") ~> (phase[p] = "critical")

=============================================================================
