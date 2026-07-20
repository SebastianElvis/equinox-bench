---------------------------- MODULE Solution ----------------------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANTS N, NoProc, MaxEpoch, MaxTimeout
VARIABLES phase, holder, inFlight, epoch, seenEpoch, timeout

vars == <<phase, holder, inFlight, epoch, seenEpoch, timeout>>

Phase == {"idle", "waiting", "critical"}
Proc == 0..(N - 1)
Coord == 0
Succ(p) == (p + 1) % N
MaybeProc == Proc \cup {NoProc}

RingOK ==
    /\ N \in Nat
    /\ N >= 2
    /\ NoProc \notin Proc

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

Init ==
    /\ RingOK
    /\ MaxEpoch \in Nat \ {0}
    /\ MaxTimeout \in Nat \ {0}
    /\ phase = [p \in Proc |-> "idle"]
    /\ holder = Coord
    /\ inFlight = NoProc
    /\ epoch = 1
    /\ seenEpoch = [p \in Proc |-> IF p = Coord THEN 1 ELSE 0]
    /\ timeout = 0

Request(p) ==
    /\ p \in Proc
    /\ phase[p] = "idle"
    /\ phase' = [phase EXCEPT ![p] = "waiting"]
    /\ UNCHANGED <<holder, inFlight, epoch, seenEpoch, timeout>>

Enter(p) ==
    /\ p \in Proc
    /\ phase[p] = "waiting"
    /\ holder = p
    /\ seenEpoch[p] = epoch
    /\ phase' = [phase EXCEPT ![p] = "critical"]
    /\ UNCHANGED <<holder, inFlight, epoch, seenEpoch, timeout>>

Exit(p) ==
    /\ p \in Proc
    /\ phase[p] = "critical"
    /\ phase' = [phase EXCEPT ![p] = "idle"]
    /\ UNCHANGED <<holder, inFlight, epoch, seenEpoch, timeout>>

Send(p) ==
    /\ p \in Proc
    /\ phase[p] = "idle"
    /\ holder = p
    /\ holder' = NoProc
    /\ inFlight' = Succ(p)
    /\ UNCHANGED <<phase, epoch, seenEpoch, timeout>>

Deliver(p) ==
    /\ p \in Proc
    /\ inFlight # NoProc
    /\ holder' = p
    /\ inFlight' = NoProc
    /\ seenEpoch' = [seenEpoch EXCEPT ![p] = epoch]
    /\ timeout' = 0
    /\ UNCHANGED <<phase, epoch>>

Drop(p) ==
    /\ p \in Proc
    /\ inFlight = p
    /\ epoch < MaxEpoch
    /\ inFlight' = NoProc
    /\ timeout' = 0
    /\ UNCHANGED <<phase, holder, epoch, seenEpoch>>

TickTimeout ==
    /\ holder = NoProc
    /\ inFlight = NoProc
    /\ timeout < MaxTimeout
    /\ timeout' = timeout + 1
    /\ UNCHANGED <<phase, holder, inFlight, epoch, seenEpoch>>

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
    /\ UNCHANGED <<phase, inFlight>>

Next ==
    \/ \E p \in Proc : Request(p)
    \/ \E p \in Proc : Enter(p)
    \/ \E p \in Proc : Exit(p)
    \/ \E p \in Proc : Send(p)
    \/ \E p \in Proc : Deliver(p)
    \/ \E p \in Proc : Drop(p)
    \/ TickTimeout
    \/ \E e \in 1..MaxEpoch : Regenerate(e)

Fairness ==
    /\ \A p \in Proc :
          /\ WF_vars(Enter(p))
          /\ WF_vars(Exit(p))
          /\ SF_vars(Send(p))
          /\ SF_vars(Deliver(p))
    /\ WF_vars(TickTimeout)
    /\ \A e \in 1..MaxEpoch : WF_vars(Regenerate(e))

Spec == Init /\ [][Next]_vars /\ Fairness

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
