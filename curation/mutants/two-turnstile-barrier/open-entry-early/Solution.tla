------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Integers, FiniteSets

CONSTANTS Thread, None, MaxRound

N == Cardinality(Thread)
Phases == {"outside", "arrivalCS", "arrivalCounted", "arrivalOpen",
           "entryWait", "inside", "departureCS", "departureCounted",
           "departureOpen", "exitWait"}
LockPhases == {"arrivalCS", "arrivalCounted", "arrivalOpen",
               "departureCS", "departureCounted", "departureOpen"}
CountedPhases == {"arrivalCounted", "arrivalOpen", "entryWait", "inside",
                  "departureCS"}

VARIABLES phase, lockOwner, count, entryPermits, exitPermits,
          arrivals, completed

vars == <<phase, lockOwner, count, entryPermits, exitPermits,
          arrivals, completed>>

Init ==
    /\ phase = [t \in Thread |-> "outside"]
    /\ lockOwner = None
    /\ count = 0
    /\ entryPermits = 0
    /\ exitPermits = 0
    /\ arrivals = [t \in Thread |-> 0]
    /\ completed = [t \in Thread |-> 0]

AcquireArrival(thread) ==
    /\ thread \in Thread
    /\ phase[thread] = "outside"
    /\ completed[thread] < MaxRound
    /\ lockOwner = None
    /\ lockOwner' = thread
    /\ phase' = [phase EXCEPT ![thread] = "arrivalCS"]
    /\ UNCHANGED <<count, entryPermits, exitPermits, arrivals, completed>>

RecordArrival(thread) ==
    /\ thread \in Thread
    /\ lockOwner = thread
    /\ phase[thread] = "arrivalCS"
    /\ count < N
    /\ count' = count + 1
    /\ arrivals' = [arrivals EXCEPT ![thread] = @ + 1]
    /\ phase' = [phase EXCEPT ![thread] = "arrivalCounted"]
    /\ UNCHANGED <<lockOwner, entryPermits, exitPermits, completed>>

OpenEntry(thread) ==
    /\ thread \in Thread
    /\ lockOwner = thread
    /\ phase[thread] = "arrivalCounted"
    /\ count >= N - 1
    /\ entryPermits = 0
    /\ exitPermits = 0
    /\ entryPermits' = N
    /\ phase' = [phase EXCEPT ![thread] = "arrivalOpen"]
    /\ UNCHANGED <<lockOwner, count, exitPermits, arrivals, completed>>

ReleaseArrival(thread) ==
    /\ thread \in Thread
    /\ lockOwner = thread
    /\ \/ /\ phase[thread] = "arrivalCounted"
          /\ count < N
       \/ phase[thread] = "arrivalOpen"
    /\ lockOwner' = None
    /\ phase' = [phase EXCEPT ![thread] = "entryWait"]
    /\ UNCHANGED <<count, entryPermits, exitPermits, arrivals, completed>>

PassEntry(thread) ==
    /\ thread \in Thread
    /\ phase[thread] = "entryWait"
    /\ entryPermits > 0
    /\ entryPermits' = entryPermits - 1
    /\ phase' = [phase EXCEPT ![thread] = "inside"]
    /\ UNCHANGED <<lockOwner, count, exitPermits, arrivals, completed>>

AcquireDeparture(thread) ==
    /\ thread \in Thread
    /\ phase[thread] = "inside"
    /\ lockOwner = None
    /\ lockOwner' = thread
    /\ phase' = [phase EXCEPT ![thread] = "departureCS"]
    /\ UNCHANGED <<count, entryPermits, exitPermits, arrivals, completed>>

RecordDeparture(thread) ==
    /\ thread \in Thread
    /\ lockOwner = thread
    /\ phase[thread] = "departureCS"
    /\ count > 0
    /\ count' = count - 1
    /\ phase' = [phase EXCEPT ![thread] = "departureCounted"]
    /\ UNCHANGED <<lockOwner, entryPermits, exitPermits, arrivals, completed>>

OpenExit(thread) ==
    /\ thread \in Thread
    /\ lockOwner = thread
    /\ phase[thread] = "departureCounted"
    /\ count = 0
    /\ entryPermits = 0
    /\ exitPermits = 0
    /\ exitPermits' = N
    /\ phase' = [phase EXCEPT ![thread] = "departureOpen"]
    /\ UNCHANGED <<lockOwner, count, entryPermits, arrivals, completed>>

ReleaseDeparture(thread) ==
    /\ thread \in Thread
    /\ lockOwner = thread
    /\ \/ /\ phase[thread] = "departureCounted"
          /\ count > 0
       \/ phase[thread] = "departureOpen"
    /\ lockOwner' = None
    /\ phase' = [phase EXCEPT ![thread] = "exitWait"]
    /\ UNCHANGED <<count, entryPermits, exitPermits, arrivals, completed>>

PassExit(thread) ==
    /\ thread \in Thread
    /\ phase[thread] = "exitWait"
    /\ exitPermits > 0
    /\ exitPermits' = exitPermits - 1
    /\ completed' = [completed EXCEPT ![thread] = @ + 1]
    /\ phase' = [phase EXCEPT ![thread] = "outside"]
    /\ UNCHANGED <<lockOwner, count, entryPermits, arrivals>>

Next ==
    \/ \E t \in Thread : AcquireArrival(t)
    \/ \E t \in Thread : RecordArrival(t)
    \/ \E t \in Thread : OpenEntry(t)
    \/ \E t \in Thread : ReleaseArrival(t)
    \/ \E t \in Thread : PassEntry(t)
    \/ \E t \in Thread : AcquireDeparture(t)
    \/ \E t \in Thread : RecordDeparture(t)
    \/ \E t \in Thread : OpenExit(t)
    \/ \E t \in Thread : ReleaseDeparture(t)
    \/ \E t \in Thread : PassExit(t)

Fairness ==
    /\ \A t \in Thread : SF_vars(AcquireArrival(t))
    /\ \A t \in Thread : WF_vars(RecordArrival(t))
    /\ \A t \in Thread : WF_vars(OpenEntry(t))
    /\ \A t \in Thread : WF_vars(ReleaseArrival(t))
    /\ \A t \in Thread : WF_vars(PassEntry(t))
    /\ \A t \in Thread : SF_vars(AcquireDeparture(t))
    /\ \A t \in Thread : WF_vars(RecordDeparture(t))
    /\ \A t \in Thread : WF_vars(OpenExit(t))
    /\ \A t \in Thread : WF_vars(ReleaseDeparture(t))
    /\ \A t \in Thread : WF_vars(PassExit(t))

Spec == Init /\ [][Next]_vars /\ Fairness

TypeOK ==
    /\ Thread # {}
    /\ None \notin Thread
    /\ MaxRound \in Nat \ {0}
    /\ phase \in [Thread -> Phases]
    /\ lockOwner \in Thread \cup {None}
    /\ count \in 0..N
    /\ entryPermits \in 0..N
    /\ exitPermits \in 0..N
    /\ arrivals \in [Thread -> 0..MaxRound]
    /\ completed \in [Thread -> 0..MaxRound]

LockSafety ==
    /\ lockOwner = None <=> ~(\E t \in Thread : phase[t] \in LockPhases)
    /\ \A t \in Thread :
         phase[t] \in LockPhases => lockOwner = t

TurnstileSafety ==
    /\ entryPermits = 0 \/ exitPermits = 0
    /\ entryPermits > 0 =>
         \E t \in Thread : phase[t] \in {"arrivalOpen", "entryWait"}
    /\ exitPermits > 0 =>
         \E t \in Thread : phase[t] \in {"departureOpen", "exitWait"}

AccountingSafety ==
    /\ count = Cardinality({t \in Thread : phase[t] \in CountedPhases})
    /\ \A t \in Thread :
         /\ completed[t] <= arrivals[t]
         /\ arrivals[t] <= completed[t] + 1
         /\ (phase[t] \in {"outside", "arrivalCS"})
              <=> (arrivals[t] = completed[t])
    /\ \A t, u \in Thread : completed[t] <= arrivals[u]

Safety == TypeOK /\ LockSafety /\ TurnstileSafety /\ AccountingSafety

Liveness ==
    \A t \in Thread, round \in 0..(MaxRound - 1) :
      (arrivals[t] = round + 1 /\ completed[t] = round) ~>
        (completed[t] = round + 1)

StateConstraint ==
    /\ \A t \in Thread : arrivals[t] <= MaxRound
    /\ \A t \in Thread : completed[t] <= MaxRound

=============================================================================
