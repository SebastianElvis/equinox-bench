------------------------------ MODULE Check ------------------------------
EXTENDS Solution

HiddenObs == <<phase, holder, inFlight, epoch, seenEpoch, timeout>>
HiddenProc == 0..(N - 1)

HiddenSafety ==
    /\ TypeOK
    /\ ~ (holder # NoProc /\ inFlight # NoProc)
    /\ \A p, q \in HiddenProc :
          (phase[p] = "critical" /\ phase[q] = "critical") => p = q
    /\ \A p \in HiddenProc :
          phase[p] = "critical" => (holder = p /\ seenEpoch[p] = epoch)
    /\ holder # NoProc => seenEpoch[holder] = epoch

HiddenLiveness ==
    \A p \in HiddenProc : (phase[p] = "waiting") ~> (phase[p] = "critical")

HiddenRequiredFairness ==
    /\ \A p \in HiddenProc :
          /\ WF_HiddenObs(Enter(p))
          /\ WF_HiddenObs(Exit(p))
          /\ SF_HiddenObs(Send(p))
          /\ SF_HiddenObs(Deliver(p))
    /\ WF_HiddenObs(TickTimeout)
    /\ \A e \in 1..MaxEpoch : WF_HiddenObs(Regenerate(e))

CriticalExists == \E p \in HiddenProc : phase[p] = "critical"
WaitingExists == \E p \in HiddenProc : phase[p] = "waiting"
InFlightExists == inFlight # NoProc
TokenAbsent == holder = NoProc /\ inFlight = NoProc
Recovered == epoch > 1 /\ holder = 0
FinalDelivered == epoch = MaxEpoch /\ \E p \in HiddenProc : seenEpoch[p] = MaxEpoch

NoCritical == ~CriticalExists
NoWaiting == ~WaitingExists
NoInFlight == ~InFlightExists
NeverAbsent == ~TokenAbsent
NeverRecovered == ~Recovered
NeverFinalDelivered == ~FinalDelivered

=============================================================================
