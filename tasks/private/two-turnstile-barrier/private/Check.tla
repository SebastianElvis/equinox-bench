-------------------------------- MODULE Check --------------------------------
EXTENDS Solution

Obs == <<phase, lockOwner, count, entryPermits, exitPermits,
         arrivals, completed>>

HiddenN == Cardinality(Thread)
HiddenLockPhases == {"arrivalCS", "arrivalCounted", "arrivalOpen",
                     "departureCS", "departureCounted", "departureOpen"}
HiddenCountedPhases == {"arrivalCounted", "arrivalOpen", "entryWait",
                        "inside", "departureCS"}

HiddenLockDiscipline ==
    /\ lockOwner = None <=>
         ~(\E t \in Thread : phase[t] \in HiddenLockPhases)
    /\ \A t \in Thread :
         phase[t] \in HiddenLockPhases => lockOwner = t

HiddenGateDiscipline ==
    /\ entryPermits > 0 =>
         entryPermits = Cardinality(
           {t \in Thread : phase[t] \in {"arrivalOpen", "entryWait"}})
    /\ exitPermits > 0 =>
         exitPermits = Cardinality(
           {t \in Thread : phase[t] \in {"departureOpen", "exitWait"}})
    /\ entryPermits = 0 \/ exitPermits = 0

HiddenAccounting ==
    /\ count =
         Cardinality({t \in Thread : phase[t] \in HiddenCountedPhases})
    /\ \A t \in Thread :
         /\ completed[t] <= arrivals[t]
         /\ arrivals[t] <= completed[t] + 1
         /\ (phase[t] \in {"outside", "arrivalCS"})
              <=> (arrivals[t] = completed[t])

HiddenBarrierProperty ==
    \A t, u \in Thread : completed[t] <= arrivals[u]

HiddenSafety ==
    /\ TypeOK
    /\ HiddenLockDiscipline
    /\ HiddenGateDiscipline
    /\ HiddenAccounting
    /\ HiddenBarrierProperty

HiddenLiveness ==
    \A t \in Thread, round \in 0..(MaxRound - 1) :
      (arrivals[t] = round + 1 /\ completed[t] = round) ~>
        (completed[t] = round + 1)

ArrivalCSExists == \E t \in Thread : phase[t] = "arrivalCS"
ArrivalCountedExists == \E t \in Thread : phase[t] = "arrivalCounted"
EntryOpenExists == entryPermits > 0
InsideExists == \E t \in Thread : phase[t] = "inside"
DepartureCountedExists == \E t \in Thread : phase[t] = "departureCounted"
ExitOpenExists == exitPermits > 0
CompletedExists == \E t \in Thread : completed[t] > 0
ReusedExists == \E t \in Thread : arrivals[t] > 1

NoArrivalCS == ~ArrivalCSExists
NoArrivalCounted == ~ArrivalCountedExists
NoEntryOpen == ~EntryOpenExists
NoInside == ~InsideExists
NoDepartureCounted == ~DepartureCountedExists
NoExitOpen == ~ExitOpenExists
NoCompleted == ~CompletedExists
NoReuse == ~ReusedExists

UnfairSpec == Init /\ [][Next]_Obs

NoPassEntryFairness ==
    /\ \A t \in Thread : SF_Obs(AcquireArrival(t))
    /\ \A t \in Thread : WF_Obs(RecordArrival(t))
    /\ \A t \in Thread : WF_Obs(OpenEntry(t))
    /\ \A t \in Thread : WF_Obs(ReleaseArrival(t))
    /\ \A t \in Thread : SF_Obs(AcquireDeparture(t))
    /\ \A t \in Thread : WF_Obs(RecordDeparture(t))
    /\ \A t \in Thread : WF_Obs(OpenExit(t))
    /\ \A t \in Thread : WF_Obs(ReleaseDeparture(t))
    /\ \A t \in Thread : WF_Obs(PassExit(t))
NoPassEntryFairSpec == Init /\ [][Next]_Obs /\ NoPassEntryFairness

NoPassExitFairness ==
    /\ \A t \in Thread : SF_Obs(AcquireArrival(t))
    /\ \A t \in Thread : WF_Obs(RecordArrival(t))
    /\ \A t \in Thread : WF_Obs(OpenEntry(t))
    /\ \A t \in Thread : WF_Obs(ReleaseArrival(t))
    /\ \A t \in Thread : WF_Obs(PassEntry(t))
    /\ \A t \in Thread : SF_Obs(AcquireDeparture(t))
    /\ \A t \in Thread : WF_Obs(RecordDeparture(t))
    /\ \A t \in Thread : WF_Obs(OpenExit(t))
    /\ \A t \in Thread : WF_Obs(ReleaseDeparture(t))
NoPassExitFairSpec == Init /\ [][Next]_Obs /\ NoPassExitFairness

=============================================================================
