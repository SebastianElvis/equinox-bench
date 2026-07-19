------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Integers, FiniteSets

CONSTANTS Thread, None, MaxRound

N == Cardinality(Thread)

\* Closed aliases required by the observable contract.
Phase == {"outside", "arrivalCS", "arrivalCounted", "arrivalOpen",
          "entryWait", "inside", "departureCS", "departureCounted",
          "departureOpen", "exitWait"}
MaybeThread == Thread \cup {None}
ParticipantCount == 0..N
Round == 0..MaxRound

LockPhases == {"arrivalCS", "arrivalCounted", "arrivalOpen",
               "departureCS", "departureCounted", "departureOpen"}
CountedPhases == {"arrivalCounted", "arrivalOpen", "entryWait", "inside",
                  "departureCS"}

ArrivalAcquirers == {"acquire-arrival"} \X Thread
ArrivalRecorders == {"record-arrival"} \X Thread
EntryOpeners == {"open-entry"} \X Thread
ArrivalReleasers == {"release-arrival"} \X Thread
EntryPassers == {"pass-entry"} \X Thread
DepartureAcquirers == {"acquire-departure"} \X Thread
DepartureRecorders == {"record-departure"} \X Thread
ExitOpeners == {"open-exit"} \X Thread
DepartureReleasers == {"release-departure"} \X Thread
ExitPassers == {"pass-exit"} \X Thread

(* --algorithm TwoTurnstileBarrier {
variables
  phase = [thread \in Thread |-> "outside"],
  lockOwner = None,
  count = 0,
  entryPermits = 0,
  exitPermits = 0,
  arrivals = [thread \in Thread |-> 0],
  completed = [thread \in Thread |-> 0];

fair+ process (ArrivalAcquirer \in ArrivalAcquirers) {
AcquireArrivalLoop:
  while (TRUE) {
    await phase[self[2]] = "outside"
          /\ completed[self[2]] < MaxRound
          /\ lockOwner = None;
    lockOwner := self[2] ||
    phase[self[2]] := "arrivalCS";
  };
}

fair process (ArrivalRecorder \in ArrivalRecorders) {
RecordArrivalLoop:
  while (TRUE) {
    await lockOwner = self[2]
          /\ phase[self[2]] = "arrivalCS"
          /\ count < N;
    count := count + 1 ||
    arrivals[self[2]] := arrivals[self[2]] + 1 ||
    phase[self[2]] := "arrivalCounted";
  };
}

fair process (EntryOpener \in EntryOpeners) {
OpenEntryLoop:
  while (TRUE) {
    await lockOwner = self[2]
          /\ phase[self[2]] = "arrivalCounted"
          /\ count = N
          /\ entryPermits = 0
          /\ exitPermits = 0;
    entryPermits := N ||
    phase[self[2]] := "arrivalOpen";
  };
}

fair process (ArrivalReleaser \in ArrivalReleasers) {
ReleaseArrivalLoop:
  while (TRUE) {
    await lockOwner = self[2]
          /\ ((phase[self[2]] = "arrivalCounted" /\ count < N)
              \/ phase[self[2]] = "arrivalOpen");
    lockOwner := None ||
    phase[self[2]] := "entryWait";
  };
}

fair process (EntryPasser \in EntryPassers) {
PassEntryLoop:
  while (TRUE) {
    await phase[self[2]] = "entryWait" /\ entryPermits > 0;
    entryPermits := entryPermits - 1 ||
    phase[self[2]] := "inside";
  };
}

fair+ process (DepartureAcquirer \in DepartureAcquirers) {
AcquireDepartureLoop:
  while (TRUE) {
    await phase[self[2]] = "inside" /\ lockOwner = None;
    lockOwner := self[2] ||
    phase[self[2]] := "departureCS";
  };
}

fair process (DepartureRecorder \in DepartureRecorders) {
RecordDepartureLoop:
  while (TRUE) {
    await lockOwner = self[2]
          /\ phase[self[2]] = "departureCS"
          /\ count > 0;
    count := count - 1 ||
    phase[self[2]] := "departureCounted";
  };
}

fair process (ExitOpener \in ExitOpeners) {
OpenExitLoop:
  while (TRUE) {
    await lockOwner = self[2]
          /\ phase[self[2]] = "departureCounted"
          /\ count = 0
          /\ entryPermits = 0
          /\ exitPermits = 0;
    exitPermits := N ||
    phase[self[2]] := "departureOpen";
  };
}

fair process (DepartureReleaser \in DepartureReleasers) {
ReleaseDepartureLoop:
  while (TRUE) {
    await lockOwner = self[2]
          /\ ((phase[self[2]] = "departureCounted" /\ count > 0)
              \/ phase[self[2]] = "departureOpen");
    lockOwner := None ||
    phase[self[2]] := "exitWait";
  };
}

fair process (ExitPasser \in ExitPassers) {
PassExitLoop:
  while (TRUE) {
    await phase[self[2]] = "exitWait" /\ exitPermits > 0;
    exitPermits := exitPermits - 1 ||
    completed[self[2]] := completed[self[2]] + 1 ||
    phase[self[2]] := "outside";
  };
}
} *)
\* BEGIN TRANSLATION (chksum(pcal) = "4bc07d97" /\ chksum(tla) = "d4254c34")
VARIABLES phase, lockOwner, count, entryPermits, exitPermits, arrivals, 
          completed

vars == << phase, lockOwner, count, entryPermits, exitPermits, arrivals, 
           completed >>

ProcSet == (ArrivalAcquirers) \cup (ArrivalRecorders) \cup (EntryOpeners) \cup (ArrivalReleasers) \cup (EntryPassers) \cup (DepartureAcquirers) \cup (DepartureRecorders) \cup (ExitOpeners) \cup (DepartureReleasers) \cup (ExitPassers)

Init == (* Global variables *)
        /\ phase = [thread \in Thread |-> "outside"]
        /\ lockOwner = None
        /\ count = 0
        /\ entryPermits = 0
        /\ exitPermits = 0
        /\ arrivals = [thread \in Thread |-> 0]
        /\ completed = [thread \in Thread |-> 0]

ArrivalAcquirer(self) == /\ phase[self[2]] = "outside"
                            /\ completed[self[2]] < MaxRound
                            /\ lockOwner = None
                         /\ /\ lockOwner' = self[2]
                            /\ phase' = [phase EXCEPT ![self[2]] = "arrivalCS"]
                         /\ UNCHANGED << count, entryPermits, exitPermits, 
                                         arrivals, completed >>

ArrivalRecorder(self) == /\ lockOwner = self[2]
                            /\ phase[self[2]] = "arrivalCS"
                            /\ count < N
                         /\ /\ arrivals' = [arrivals EXCEPT ![self[2]] = arrivals[self[2]] + 1]
                            /\ count' = count + 1
                            /\ phase' = [phase EXCEPT ![self[2]] = "arrivalCounted"]
                         /\ UNCHANGED << lockOwner, entryPermits, exitPermits, 
                                         completed >>

EntryOpener(self) == /\ lockOwner = self[2]
                        /\ phase[self[2]] = "arrivalCounted"
                        /\ count = N
                        /\ entryPermits = 0
                        /\ exitPermits = 0
                     /\ /\ entryPermits' = N
                        /\ phase' = [phase EXCEPT ![self[2]] = "arrivalOpen"]
                     /\ UNCHANGED << lockOwner, count, exitPermits, arrivals, 
                                     completed >>

ArrivalReleaser(self) == /\ lockOwner = self[2]
                            /\ ((phase[self[2]] = "arrivalCounted" /\ count < N)
                                \/ phase[self[2]] = "arrivalOpen")
                         /\ /\ lockOwner' = None
                            /\ phase' = [phase EXCEPT ![self[2]] = "entryWait"]
                         /\ UNCHANGED << count, entryPermits, exitPermits, 
                                         arrivals, completed >>

EntryPasser(self) == /\ phase[self[2]] = "entryWait" /\ entryPermits > 0
                     /\ /\ entryPermits' = entryPermits - 1
                        /\ phase' = [phase EXCEPT ![self[2]] = "inside"]
                     /\ UNCHANGED << lockOwner, count, exitPermits, arrivals, 
                                     completed >>

DepartureAcquirer(self) == /\ phase[self[2]] = "inside" /\ lockOwner = None
                           /\ /\ lockOwner' = self[2]
                              /\ phase' = [phase EXCEPT ![self[2]] = "departureCS"]
                           /\ UNCHANGED << count, entryPermits, exitPermits, 
                                           arrivals, completed >>

DepartureRecorder(self) == /\ lockOwner = self[2]
                              /\ phase[self[2]] = "departureCS"
                              /\ count > 0
                           /\ /\ count' = count - 1
                              /\ phase' = [phase EXCEPT ![self[2]] = "departureCounted"]
                           /\ UNCHANGED << lockOwner, entryPermits, 
                                           exitPermits, arrivals, completed >>

ExitOpener(self) == /\ lockOwner = self[2]
                       /\ phase[self[2]] = "departureCounted"
                       /\ count = 0
                       /\ entryPermits = 0
                       /\ exitPermits = 0
                    /\ /\ exitPermits' = N
                       /\ phase' = [phase EXCEPT ![self[2]] = "departureOpen"]
                    /\ UNCHANGED << lockOwner, count, entryPermits, arrivals, 
                                    completed >>

DepartureReleaser(self) == /\ lockOwner = self[2]
                              /\ ((phase[self[2]] = "departureCounted" /\ count > 0)
                                  \/ phase[self[2]] = "departureOpen")
                           /\ /\ lockOwner' = None
                              /\ phase' = [phase EXCEPT ![self[2]] = "exitWait"]
                           /\ UNCHANGED << count, entryPermits, exitPermits, 
                                           arrivals, completed >>

ExitPasser(self) == /\ phase[self[2]] = "exitWait" /\ exitPermits > 0
                    /\ /\ completed' = [completed EXCEPT ![self[2]] = completed[self[2]] + 1]
                       /\ exitPermits' = exitPermits - 1
                       /\ phase' = [phase EXCEPT ![self[2]] = "outside"]
                    /\ UNCHANGED << lockOwner, count, entryPermits, arrivals >>

Next == (\E self \in ArrivalAcquirers: ArrivalAcquirer(self))
           \/ (\E self \in ArrivalRecorders: ArrivalRecorder(self))
           \/ (\E self \in EntryOpeners: EntryOpener(self))
           \/ (\E self \in ArrivalReleasers: ArrivalReleaser(self))
           \/ (\E self \in EntryPassers: EntryPasser(self))
           \/ (\E self \in DepartureAcquirers: DepartureAcquirer(self))
           \/ (\E self \in DepartureRecorders: DepartureRecorder(self))
           \/ (\E self \in ExitOpeners: ExitOpener(self))
           \/ (\E self \in DepartureReleasers: DepartureReleaser(self))
           \/ (\E self \in ExitPassers: ExitPasser(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in ArrivalAcquirers : SF_vars(ArrivalAcquirer(self))
        /\ \A self \in ArrivalRecorders : WF_vars(ArrivalRecorder(self))
        /\ \A self \in EntryOpeners : WF_vars(EntryOpener(self))
        /\ \A self \in ArrivalReleasers : WF_vars(ArrivalReleaser(self))
        /\ \A self \in EntryPassers : WF_vars(EntryPasser(self))
        /\ \A self \in DepartureAcquirers : SF_vars(DepartureAcquirer(self))
        /\ \A self \in DepartureRecorders : WF_vars(DepartureRecorder(self))
        /\ \A self \in ExitOpeners : WF_vars(ExitOpener(self))
        /\ \A self \in DepartureReleasers : WF_vars(DepartureReleaser(self))
        /\ \A self \in ExitPassers : WF_vars(ExitPasser(self))

\* END TRANSLATION 

\* The PlusCal translator inserts vars, Init, all ten process actions, Next,
\* and the fairness-bearing Spec here. This source intentionally contains no
\* hand-written translation block.

AcquireArrival(thread) ==
    thread \in Thread /\
    ArrivalAcquirer(<<"acquire-arrival", thread>>)

RecordArrival(thread) ==
    thread \in Thread /\
    ArrivalRecorder(<<"record-arrival", thread>>)

OpenEntry(thread) ==
    thread \in Thread /\
    EntryOpener(<<"open-entry", thread>>)

ReleaseArrival(thread) ==
    thread \in Thread /\
    ArrivalReleaser(<<"release-arrival", thread>>)

PassEntry(thread) ==
    thread \in Thread /\
    EntryPasser(<<"pass-entry", thread>>)

AcquireDeparture(thread) ==
    thread \in Thread /\
    DepartureAcquirer(<<"acquire-departure", thread>>)

RecordDeparture(thread) ==
    thread \in Thread /\
    DepartureRecorder(<<"record-departure", thread>>)

OpenExit(thread) ==
    thread \in Thread /\
    ExitOpener(<<"open-exit", thread>>)

ReleaseDeparture(thread) ==
    thread \in Thread /\
    DepartureReleaser(<<"release-departure", thread>>)

PassExit(thread) ==
    thread \in Thread /\
    ExitPasser(<<"pass-exit", thread>>)

TypeOK ==
    /\ Thread # {}
    /\ None \notin Thread
    /\ MaxRound \in Nat \ {0}
    /\ phase \in [Thread -> Phase]
    /\ lockOwner \in MaybeThread
    /\ count \in ParticipantCount
    /\ entryPermits \in ParticipantCount
    /\ exitPermits \in ParticipantCount
    /\ arrivals \in [Thread -> Round]
    /\ completed \in [Thread -> Round]

LockSafety ==
    /\ lockOwner = None <=> ~(\E thread \in Thread :
                                  phase[thread] \in LockPhases)
    /\ \A thread \in Thread :
         phase[thread] \in LockPhases => lockOwner = thread

TurnstileSafety ==
    /\ entryPermits = 0 \/ exitPermits = 0
    /\ entryPermits > 0 =>
         \E thread \in Thread :
           phase[thread] \in {"arrivalOpen", "entryWait"}
    /\ exitPermits > 0 =>
         \E thread \in Thread :
           phase[thread] \in {"departureOpen", "exitWait"}

AccountingSafety ==
    /\ count = Cardinality({thread \in Thread :
                              phase[thread] \in CountedPhases})
    /\ \A thread \in Thread :
         /\ completed[thread] <= arrivals[thread]
         /\ arrivals[thread] <= completed[thread] + 1
         /\ (phase[thread] \in {"outside", "arrivalCS"})
              <=> (arrivals[thread] = completed[thread])
    /\ \A thread, other \in Thread :
         completed[thread] <= arrivals[other]

Safety == TypeOK /\ LockSafety /\ TurnstileSafety /\ AccountingSafety

Liveness ==
    \A thread \in Thread, round \in 0..(MaxRound - 1) :
      (arrivals[thread] = round + 1 /\ completed[thread] = round) ~>
        (completed[thread] = round + 1)

StateConstraint ==
    /\ \A thread \in Thread : arrivals[thread] <= MaxRound
    /\ \A thread \in Thread : completed[thread] <= MaxRound

=============================================================================
