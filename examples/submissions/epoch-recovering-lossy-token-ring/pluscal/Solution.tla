---------------------------- MODULE Solution ----------------------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANTS N, NoProc, MaxEpoch, MaxTimeout

Proc == 0..(N - 1)
Coord == 0
Succ(p) == (p + 1) % N
Phase == {"idle", "waiting", "critical"}
MaybeProc == Proc \cup {NoProc}

Requesters == {"request"} \X Proc
Enterers == {"enter"} \X Proc
Exiters == {"exit"} \X Proc
Senders == {"send"} \X Proc
Deliverers == {"deliver"} \X Proc
Droppers == {"drop"} \X Proc
Regenerators == {"regen"} \X (1..MaxEpoch)
Tickers == {"tick"}

RingOK ==
    /\ N \in Nat
    /\ N >= 2
    /\ NoProc \notin Proc

(* --algorithm EpochRecoveringToken {
variables phase = [p \in Proc |-> "idle"],
          holder = Coord,
          inFlight = NoProc,
          epoch = 1,
          seenEpoch = [p \in Proc |-> IF p = Coord THEN 1 ELSE 0],
          timeout = 0,
          witnessTag = 0;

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
    await phase[self[2]] = "waiting" /\ holder = self[2]
          /\ seenEpoch[self[2]] = epoch;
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

fair+ process (Sender \in Senders) {
SendLoop:
  while (TRUE) {
    await phase[self[2]] = "idle" /\ holder = self[2];
    holder := NoProc ||
    inFlight := Succ(self[2]);
  };
}

fair+ process (Deliverer \in Deliverers) {
DeliverLoop:
  while (TRUE) {
    await inFlight = self[2];
    holder := self[2] ||
    inFlight := NoProc ||
    seenEpoch[self[2]] := epoch ||
    timeout := 0;
  };
}

process (Dropper \in Droppers) {
DropLoop:
  while (TRUE) {
    await inFlight = self[2] /\ epoch < MaxEpoch;
    inFlight := NoProc ||
    timeout := 0;
  };
}

fair process (Ticker \in Tickers) {
TickLoop:
  while (TRUE) {
    await holder = NoProc /\ inFlight = NoProc /\ timeout < MaxTimeout;
    timeout := timeout + 1;
  };
}

fair process (Regenerator \in Regenerators) {
RegenerateLoop:
  while (TRUE) {
    await holder = NoProc /\ inFlight = NoProc /\ timeout = MaxTimeout
          /\ self[2] = epoch + 1;
    epoch := self[2] ||
    holder := Coord ||
    seenEpoch[Coord] := self[2] ||
    timeout := 0;
  };
}
} *)

\* BEGIN TRANSLATION
VARIABLES phase, holder, inFlight, epoch, seenEpoch, timeout, witnessTag

vars == << phase, holder, inFlight, epoch, seenEpoch, timeout, witnessTag >>

ProcSet == (Requesters) \cup (Enterers) \cup (Exiters) \cup (Senders) \cup (Deliverers) \cup (Droppers) \cup (Tickers) \cup (Regenerators)

Init == (* Global variables *)
        /\ phase = [p \in Proc |-> "idle"]
        /\ holder = Coord
        /\ inFlight = NoProc
        /\ epoch = 1
        /\ seenEpoch = [p \in Proc |-> IF p = Coord THEN 1 ELSE 0]
        /\ timeout = 0
        /\ witnessTag = 0

Requester(self) == /\ phase[self[2]] = "idle"
                   /\ phase' = [phase EXCEPT ![self[2]] = "waiting"]
                   /\ UNCHANGED << holder, inFlight, epoch, seenEpoch, timeout, 
                                   witnessTag >>

Enterer(self) == /\ phase[self[2]] = "waiting" /\ holder = self[2]
                    /\ seenEpoch[self[2]] = epoch
                 /\ phase' = [phase EXCEPT ![self[2]] = "critical"]
                 /\ UNCHANGED << holder, inFlight, epoch, seenEpoch, timeout, 
                                 witnessTag >>

Exiter(self) == /\ phase[self[2]] = "critical"
                /\ phase' = [phase EXCEPT ![self[2]] = "idle"]
                /\ UNCHANGED << holder, inFlight, epoch, seenEpoch, timeout, 
                                witnessTag >>

Sender(self) == /\ phase[self[2]] = "idle" /\ holder = self[2]
                /\ /\ holder' = NoProc
                   /\ inFlight' = Succ(self[2])
                /\ UNCHANGED << phase, epoch, seenEpoch, timeout, witnessTag >>

Deliverer(self) == /\ inFlight = self[2]
                   /\ /\ holder' = self[2]
                      /\ inFlight' = NoProc
                      /\ seenEpoch' = [seenEpoch EXCEPT ![self[2]] = epoch]
                      /\ timeout' = 0
                   /\ UNCHANGED << phase, epoch, witnessTag >>

Dropper(self) == /\ inFlight = self[2] /\ epoch < MaxEpoch
                 /\ /\ inFlight' = NoProc
                    /\ timeout' = 0
                 /\ UNCHANGED << phase, holder, epoch, seenEpoch, witnessTag >>

Ticker(self) == /\ holder = NoProc /\ inFlight = NoProc /\ timeout < MaxTimeout
                /\ timeout' = timeout + 1
                /\ UNCHANGED << phase, holder, inFlight, epoch, seenEpoch, 
                                witnessTag >>

Regenerator(self) == /\ holder = NoProc /\ inFlight = NoProc /\ timeout = MaxTimeout
                        /\ self[2] = epoch + 1
                     /\ /\ epoch' = self[2]
                        /\ holder' = Coord
                        /\ seenEpoch' = [seenEpoch EXCEPT ![Coord] = self[2]]
                        /\ timeout' = 0
                     /\ UNCHANGED << phase, inFlight, witnessTag >>

Next == (\E self \in Requesters: Requester(self))
           \/ (\E self \in Enterers: Enterer(self))
           \/ (\E self \in Exiters: Exiter(self))
           \/ (\E self \in Senders: Sender(self))
           \/ (\E self \in Deliverers: Deliverer(self))
           \/ (\E self \in Droppers: Dropper(self))
           \/ (\E self \in Tickers: Ticker(self))
           \/ (\E self \in Regenerators: Regenerator(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Enterers : WF_vars(Enterer(self))
        /\ \A self \in Exiters : WF_vars(Exiter(self))
        /\ \A self \in Senders : SF_vars(Sender(self))
        /\ \A self \in Deliverers : SF_vars(Deliverer(self))
        /\ \A self \in Tickers : WF_vars(Ticker(self))
        /\ \A self \in Regenerators : WF_vars(Regenerator(self))

\* END TRANSLATION

Request(p) ==
    /\ p \in Proc
    /\ phase[p] = "idle"
    /\ phase' = [phase EXCEPT ![p] = "waiting"]
    /\ UNCHANGED <<holder, inFlight, epoch, seenEpoch, timeout, witnessTag>>

Enter(p) ==
    /\ p \in Proc
    /\ phase[p] = "waiting"
    /\ holder = p
    /\ seenEpoch[p] = epoch
    /\ phase' = [phase EXCEPT ![p] = "critical"]
    /\ UNCHANGED <<holder, inFlight, epoch, seenEpoch, timeout, witnessTag>>

Exit(p) ==
    /\ p \in Proc
    /\ phase[p] = "critical"
    /\ phase' = [phase EXCEPT ![p] = "idle"]
    /\ UNCHANGED <<holder, inFlight, epoch, seenEpoch, timeout, witnessTag>>

Send(p) ==
    /\ p \in Proc
    /\ phase[p] = "idle"
    /\ holder = p
    /\ holder' = NoProc
    /\ inFlight' = Succ(p)
    /\ UNCHANGED <<phase, epoch, seenEpoch, timeout, witnessTag>>

Deliver(p) ==
    /\ p \in Proc
    /\ inFlight = p
    /\ holder' = p
    /\ inFlight' = NoProc
    /\ seenEpoch' = [seenEpoch EXCEPT ![p] = epoch]
    /\ timeout' = 0
    /\ UNCHANGED <<phase, epoch, witnessTag>>

Drop(p) ==
    /\ p \in Proc
    /\ inFlight = p
    /\ epoch < MaxEpoch
    /\ inFlight' = NoProc
    /\ timeout' = 0
    /\ UNCHANGED <<phase, holder, epoch, seenEpoch, witnessTag>>

TickTimeout ==
    /\ holder = NoProc
    /\ inFlight = NoProc
    /\ timeout < MaxTimeout
    /\ timeout' = timeout + 1
    /\ UNCHANGED <<phase, holder, inFlight, epoch, seenEpoch, witnessTag>>

Regenerate(e) ==
    /\ e \in 1..MaxEpoch
    /\ holder = NoProc
    /\ inFlight = NoProc
    /\ timeout = MaxTimeout
    /\ e = epoch + 1
    /\ epoch' = e
    /\ holder' = Coord
    /\ seenEpoch' = [seenEpoch EXCEPT ![Coord] = e]
    /\ timeout' = 0
    /\ UNCHANGED <<phase, inFlight, witnessTag>>

TypeOK ==
    /\ RingOK
    /\ MaxEpoch \in Nat \ {0}
    /\ MaxTimeout \in Nat \ {0}
    /\ phase \in [Proc -> Phase]
    /\ holder \in MaybeProc
    /\ inFlight \in MaybeProc
    /\ epoch \in 1..MaxEpoch
    /\ seenEpoch \in [Proc -> 0..MaxEpoch]
    /\ timeout \in 0..MaxTimeout
    /\ holder # NoProc => inFlight = NoProc
    /\ witnessTag = 0

Safety ==
    /\ TypeOK
    /\ \A p, q \in Proc :
          (phase[p] = "critical" /\ phase[q] = "critical") => p = q
    /\ \A p \in Proc :
          phase[p] = "critical" => (holder = p /\ seenEpoch[p] = epoch)

Liveness ==
    \A p \in Proc : (phase[p] = "waiting") ~> (phase[p] = "critical")

StateConstraint == TypeOK
Symmetry == { [p \in Proc |-> p] }

=============================================================================
