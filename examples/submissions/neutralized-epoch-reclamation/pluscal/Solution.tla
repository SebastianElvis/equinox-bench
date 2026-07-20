------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANTS Thread, Record, MaxEpoch, MaxIncarnation, None

ASSUME /\ Thread # {}
       /\ Record # {}
       /\ MaxEpoch \in Nat \ {0}
       /\ MaxIncarnation \in Nat \ {0}
       /\ None \notin Thread \cup Record \cup (0..MaxEpoch)

Epochs == 0..MaxEpoch
Phases == {"quiescent", "active", "neutralized", "recovering", "crashed"}

Beginners == {<<"begin", t>> : t \in Thread}
Acquirers ==
    UNION {{<<"acquire", t, r>> : r \in Record} : t \in Thread}
Retirers ==
    UNION {{<<"retire", t, r>> : r \in Record} : t \in Thread}
Enders == {<<"end", t>> : t \in Thread}
Requesters ==
    UNION {{<<"request", requester, target>> :
              target \in Thread \ {requester}} :
            requester \in Thread}
Deliverers == {<<"deliver", t>> : t \in Thread}
Crashers == {<<"crash", t>> : t \in Thread}
NeutralizedRecoveryStarters ==
    {<<"neutralized-recovery", t>> : t \in Thread}
CrashRecoveryStarters == {<<"crash-recovery", t>> : t \in Thread}
RecoveryCompleters == {<<"complete-recovery", t>> : t \in Thread}
Advancers == {<<"advance", t>> : t \in Thread}
Reclaimers ==
    UNION {{<<"reclaim", t, r>> : r \in Record} : t \in Thread}

(* --algorithm NeutralizedEpochReclamation {
variables
  phase = [t \in Thread |-> "quiescent"],
  globalEpoch = 0,
  incarnation = [t \in Thread |-> 0],
  announcedEpoch = [t \in Thread |-> 0],
  announcedIncarnation = [t \in Thread |-> 0],
  held = [t \in Thread |-> {}],
  live = Record,
  bags = [t \in Thread |-> [e \in Epochs |-> {}]],
  retiredAt = [r \in Record |-> None],
  retireOwner = [r \in Record |-> None],
  pendingSignal = [t \in Thread |-> FALSE],
  signalFrom = [t \in Thread |-> None],
  reclaimed = {};

process (Beginner \in Beginners) {
BeginLoop:
  while (TRUE) {
    await phase[self[2]] = "quiescent";
    phase[self[2]] := "active" ||
    announcedEpoch[self[2]] := globalEpoch ||
    announcedIncarnation[self[2]] := incarnation[self[2]] ||
    held[self[2]] := {};
  };
}

process (Acquirer \in Acquirers) {
AcquireLoop:
  while (TRUE) {
    await phase[self[2]] = "active" /\ self[3] \in live;
    held[self[2]] := held[self[2]] \cup {self[3]};
  };
}

process (Retirer \in Retirers) {
RetireLoop:
  while (TRUE) {
    await phase[self[2]] = "active" /\ self[3] \in live;
    live := live \ {self[3]} ||
    bags[self[2]][globalEpoch] :=
        bags[self[2]][globalEpoch] \cup {self[3]} ||
    retiredAt[self[3]] := globalEpoch ||
    retireOwner[self[3]] := self[2];
  };
}

fair process (Ender \in Enders) {
EndLoop:
  while (TRUE) {
    await phase[self[2]] = "active";
    phase[self[2]] := "quiescent" ||
    held[self[2]] := {} ||
    announcedEpoch[self[2]] := globalEpoch ||
    announcedIncarnation[self[2]] := incarnation[self[2]] ||
    pendingSignal[self[2]] := FALSE ||
    signalFrom[self[2]] := None;
  };
}

process (Requester \in Requesters) {
RequestLoop:
  while (TRUE) {
    await phase[self[2]] = "active"
          /\ phase[self[3]] = "active"
          /\ incarnation[self[3]] < MaxIncarnation
          /\ ~pendingSignal[self[3]]
          /\ ~(announcedEpoch[self[3]] = globalEpoch
               /\ announcedIncarnation[self[3]] = incarnation[self[3]]);
    pendingSignal[self[3]] := TRUE ||
    signalFrom[self[3]] := self[2];
  };
}

fair process (Deliverer \in Deliverers) {
DeliverLoop:
  while (TRUE) {
    await phase[self[2]] = "active" /\ pendingSignal[self[2]];
    phase[self[2]] := "neutralized" ||
    held[self[2]] := {} ||
    pendingSignal[self[2]] := FALSE;
  };
}

process (Crasher \in Crashers) {
CrashLoop:
  while (TRUE) {
    await phase[self[2]] \in {"active", "recovering"};
    phase[self[2]] := "crashed" ||
    held[self[2]] := {} ||
    pendingSignal[self[2]] := FALSE;
  };
}

fair process (NeutralizedRecoveryStarter
                \in NeutralizedRecoveryStarters) {
NeutralizedRecoveryLoop:
  while (TRUE) {
    await phase[self[2]] = "neutralized"
          /\ incarnation[self[2]] < MaxIncarnation;
    phase[self[2]] := "recovering" ||
    incarnation[self[2]] := incarnation[self[2]] + 1 ||
    held[self[2]] := {};
  };
}

process (CrashRecoveryStarter \in CrashRecoveryStarters) {
CrashRecoveryLoop:
  while (TRUE) {
    await phase[self[2]] = "crashed"
          /\ incarnation[self[2]] < MaxIncarnation;
    phase[self[2]] := "recovering" ||
    incarnation[self[2]] := incarnation[self[2]] + 1 ||
    held[self[2]] := {};
  };
}

fair process (RecoveryCompleter \in RecoveryCompleters) {
CompleteRecoveryLoop:
  while (TRUE) {
    await phase[self[2]] = "recovering";
    phase[self[2]] := "quiescent" ||
    held[self[2]] := {} ||
    announcedEpoch[self[2]] := globalEpoch ||
    announcedIncarnation[self[2]] := incarnation[self[2]] ||
    pendingSignal[self[2]] := FALSE ||
    signalFrom[self[2]] := None;
  };
}

process (Advancer \in Advancers) {
AdvanceLoop:
  while (TRUE) {
    await phase[self[2]] = "active"
          /\ globalEpoch < MaxEpoch
          /\ \A t \in Thread :
                phase[t] \in {"quiescent", "neutralized", "crashed"}
                \/ (phase[t] = "active"
                    /\ announcedEpoch[t] = globalEpoch
                    /\ announcedIncarnation[t] = incarnation[t]);
    globalEpoch := globalEpoch + 1;
  };
}

fair process (Reclaimer \in Reclaimers) {
ReclaimLoop:
  while (TRUE) {
    await phase[self[2]] \in {"quiescent", "active"}
          /\ retireOwner[self[3]] = self[2]
          /\ self[3] \in bags[self[2]][retiredAt[self[3]]]
          /\ globalEpoch >= retiredAt[self[3]] + 2
          /\ \A t \in Thread : self[3] \notin held[t];
    bags[self[2]][retiredAt[self[3]]] :=
        bags[self[2]][retiredAt[self[3]]] \ {self[3]} ||
    reclaimed := reclaimed \cup {self[3]};
  };
}
} *)
\* BEGIN TRANSLATION (chksum(pcal) = "fa1154" /\ chksum(tla) = "a0aaa5d1")
VARIABLES phase, globalEpoch, incarnation, announcedEpoch, 
          announcedIncarnation, held, live, bags, retiredAt, retireOwner, 
          pendingSignal, signalFrom, reclaimed

vars == << phase, globalEpoch, incarnation, announcedEpoch, 
           announcedIncarnation, held, live, bags, retiredAt, retireOwner, 
           pendingSignal, signalFrom, reclaimed >>

ProcSet == (Beginners) \cup (Acquirers) \cup (Retirers) \cup (Enders) \cup (Requesters) \cup (Deliverers) \cup (Crashers) \cup (NeutralizedRecoveryStarters) \cup (CrashRecoveryStarters) \cup (RecoveryCompleters) \cup (Advancers) \cup (Reclaimers)

Init == (* Global variables *)
        /\ phase = [t \in Thread |-> "quiescent"]
        /\ globalEpoch = 0
        /\ incarnation = [t \in Thread |-> 0]
        /\ announcedEpoch = [t \in Thread |-> 0]
        /\ announcedIncarnation = [t \in Thread |-> 0]
        /\ held = [t \in Thread |-> {}]
        /\ live = Record
        /\ bags = [t \in Thread |-> [e \in Epochs |-> {}]]
        /\ retiredAt = [r \in Record |-> None]
        /\ retireOwner = [r \in Record |-> None]
        /\ pendingSignal = [t \in Thread |-> FALSE]
        /\ signalFrom = [t \in Thread |-> None]
        /\ reclaimed = {}

Beginner(self) == /\ phase[self[2]] = "quiescent"
                  /\ /\ announcedEpoch' = [announcedEpoch EXCEPT ![self[2]] = globalEpoch]
                     /\ announcedIncarnation' = [announcedIncarnation EXCEPT ![self[2]] = incarnation[self[2]]]
                     /\ held' = [held EXCEPT ![self[2]] = {}]
                     /\ phase' = [phase EXCEPT ![self[2]] = "active"]
                  /\ UNCHANGED << globalEpoch, incarnation, live, bags, 
                                  retiredAt, retireOwner, pendingSignal, 
                                  signalFrom, reclaimed >>

Acquirer(self) == /\ phase[self[2]] = "active" /\ self[3] \in live
                  /\ held' = [held EXCEPT ![self[2]] = held[self[2]] \cup {self[3]}]
                  /\ UNCHANGED << phase, globalEpoch, incarnation, 
                                  announcedEpoch, announcedIncarnation, live, 
                                  bags, retiredAt, retireOwner, pendingSignal, 
                                  signalFrom, reclaimed >>

Retirer(self) == /\ phase[self[2]] = "active" /\ self[3] \in live
                 /\ /\ bags' = [bags EXCEPT ![self[2]][globalEpoch] = bags[self[2]][globalEpoch] \cup {self[3]}]
                    /\ live' = live \ {self[3]}
                    /\ retireOwner' = [retireOwner EXCEPT ![self[3]] = self[2]]
                    /\ retiredAt' = [retiredAt EXCEPT ![self[3]] = globalEpoch]
                 /\ UNCHANGED << phase, globalEpoch, incarnation, 
                                 announcedEpoch, announcedIncarnation, held, 
                                 pendingSignal, signalFrom, reclaimed >>

Ender(self) == /\ phase[self[2]] = "active"
               /\ /\ announcedEpoch' = [announcedEpoch EXCEPT ![self[2]] = globalEpoch]
                  /\ announcedIncarnation' = [announcedIncarnation EXCEPT ![self[2]] = incarnation[self[2]]]
                  /\ held' = [held EXCEPT ![self[2]] = {}]
                  /\ pendingSignal' = [pendingSignal EXCEPT ![self[2]] = FALSE]
                  /\ phase' = [phase EXCEPT ![self[2]] = "quiescent"]
                  /\ signalFrom' = [signalFrom EXCEPT ![self[2]] = None]
               /\ UNCHANGED << globalEpoch, incarnation, live, bags, retiredAt, 
                               retireOwner, reclaimed >>

Requester(self) == /\ phase[self[2]] = "active"
                      /\ phase[self[3]] = "active"
                      /\ incarnation[self[3]] < MaxIncarnation
                      /\ ~pendingSignal[self[3]]
                      /\ ~(announcedEpoch[self[3]] = globalEpoch
                           /\ announcedIncarnation[self[3]] = incarnation[self[3]])
                   /\ /\ pendingSignal' = [pendingSignal EXCEPT ![self[3]] = TRUE]
                      /\ signalFrom' = [signalFrom EXCEPT ![self[3]] = self[2]]
                   /\ UNCHANGED << phase, globalEpoch, incarnation, 
                                   announcedEpoch, announcedIncarnation, held, 
                                   live, bags, retiredAt, retireOwner, 
                                   reclaimed >>

Deliverer(self) == /\ phase[self[2]] = "active" /\ pendingSignal[self[2]]
                   /\ /\ held' = [held EXCEPT ![self[2]] = {}]
                      /\ pendingSignal' = [pendingSignal EXCEPT ![self[2]] = FALSE]
                      /\ phase' = [phase EXCEPT ![self[2]] = "neutralized"]
                   /\ UNCHANGED << globalEpoch, incarnation, announcedEpoch, 
                                   announcedIncarnation, live, bags, retiredAt, 
                                   retireOwner, signalFrom, reclaimed >>

Crasher(self) == /\ phase[self[2]] \in {"active", "recovering"}
                 /\ /\ held' = [held EXCEPT ![self[2]] = {}]
                    /\ pendingSignal' = [pendingSignal EXCEPT ![self[2]] = FALSE]
                    /\ phase' = [phase EXCEPT ![self[2]] = "crashed"]
                 /\ UNCHANGED << globalEpoch, incarnation, announcedEpoch, 
                                 announcedIncarnation, live, bags, retiredAt, 
                                 retireOwner, signalFrom, reclaimed >>

NeutralizedRecoveryStarter(self) == /\ phase[self[2]] = "neutralized"
                                       /\ incarnation[self[2]] < MaxIncarnation
                                    /\ /\ held' = [held EXCEPT ![self[2]] = {}]
                                       /\ incarnation' = [incarnation EXCEPT ![self[2]] = incarnation[self[2]] + 1]
                                       /\ phase' = [phase EXCEPT ![self[2]] = "recovering"]
                                    /\ UNCHANGED << globalEpoch, 
                                                    announcedEpoch, 
                                                    announcedIncarnation, live, 
                                                    bags, retiredAt, 
                                                    retireOwner, pendingSignal, 
                                                    signalFrom, reclaimed >>

CrashRecoveryStarter(self) == /\ phase[self[2]] = "crashed"
                                 /\ incarnation[self[2]] < MaxIncarnation
                              /\ /\ held' = [held EXCEPT ![self[2]] = {}]
                                 /\ incarnation' = [incarnation EXCEPT ![self[2]] = incarnation[self[2]] + 1]
                                 /\ phase' = [phase EXCEPT ![self[2]] = "recovering"]
                              /\ UNCHANGED << globalEpoch, announcedEpoch, 
                                              announcedIncarnation, live, bags, 
                                              retiredAt, retireOwner, 
                                              pendingSignal, signalFrom, 
                                              reclaimed >>

RecoveryCompleter(self) == /\ phase[self[2]] = "recovering"
                           /\ /\ announcedEpoch' = [announcedEpoch EXCEPT ![self[2]] = globalEpoch]
                              /\ announcedIncarnation' = [announcedIncarnation EXCEPT ![self[2]] = incarnation[self[2]]]
                              /\ held' = [held EXCEPT ![self[2]] = {}]
                              /\ pendingSignal' = [pendingSignal EXCEPT ![self[2]] = FALSE]
                              /\ phase' = [phase EXCEPT ![self[2]] = "quiescent"]
                              /\ signalFrom' = [signalFrom EXCEPT ![self[2]] = None]
                           /\ UNCHANGED << globalEpoch, incarnation, live, 
                                           bags, retiredAt, retireOwner, 
                                           reclaimed >>

Advancer(self) == /\ phase[self[2]] = "active"
                     /\ globalEpoch < MaxEpoch
                     /\ \A t \in Thread :
                           phase[t] \in {"quiescent", "neutralized", "crashed"}
                           \/ (phase[t] = "active"
                               /\ announcedEpoch[t] = globalEpoch
                               /\ announcedIncarnation[t] = incarnation[t])
                  /\ globalEpoch' = globalEpoch + 1
                  /\ UNCHANGED << phase, incarnation, announcedEpoch, 
                                  announcedIncarnation, held, live, bags, 
                                  retiredAt, retireOwner, pendingSignal, 
                                  signalFrom, reclaimed >>

Reclaimer(self) == /\ phase[self[2]] \in {"quiescent", "active"}
                      /\ retireOwner[self[3]] = self[2]
                      /\ self[3] \in bags[self[2]][retiredAt[self[3]]]
                      /\ globalEpoch >= retiredAt[self[3]] + 2
                      /\ \A t \in Thread : self[3] \notin held[t]
                   /\ /\ bags' = [bags EXCEPT ![self[2]][retiredAt[self[3]]] = bags[self[2]][retiredAt[self[3]]] \ {self[3]}]
                      /\ reclaimed' = (reclaimed \cup {self[3]})
                   /\ UNCHANGED << phase, globalEpoch, incarnation, 
                                   announcedEpoch, announcedIncarnation, held, 
                                   live, retiredAt, retireOwner, pendingSignal, 
                                   signalFrom >>

Next == (\E self \in Beginners: Beginner(self))
           \/ (\E self \in Acquirers: Acquirer(self))
           \/ (\E self \in Retirers: Retirer(self))
           \/ (\E self \in Enders: Ender(self))
           \/ (\E self \in Requesters: Requester(self))
           \/ (\E self \in Deliverers: Deliverer(self))
           \/ (\E self \in Crashers: Crasher(self))
           \/ (\E self \in NeutralizedRecoveryStarters: NeutralizedRecoveryStarter(self))
           \/ (\E self \in CrashRecoveryStarters: CrashRecoveryStarter(self))
           \/ (\E self \in RecoveryCompleters: RecoveryCompleter(self))
           \/ (\E self \in Advancers: Advancer(self))
           \/ (\E self \in Reclaimers: Reclaimer(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Enders : WF_vars(Ender(self))
        /\ \A self \in Deliverers : WF_vars(Deliverer(self))
        /\ \A self \in NeutralizedRecoveryStarters : WF_vars(NeutralizedRecoveryStarter(self))
        /\ \A self \in RecoveryCompleters : WF_vars(RecoveryCompleter(self))
        /\ \A self \in Reclaimers : WF_vars(Reclaimer(self))

\* END TRANSLATION 

\* The PlusCal translator inserts the executable state machine here.

BeginOperation(t) ==
    t \in Thread /\ Beginner(<<"begin", t>>)

AcquireRecord(t, r) ==
    t \in Thread /\ r \in Record /\ Acquirer(<<"acquire", t, r>>)

RetireRecord(t, r) ==
    t \in Thread /\ r \in Record /\ Retirer(<<"retire", t, r>>)

EndOperation(t) ==
    t \in Thread /\ Ender(<<"end", t>>)

RequestNeutralization(requester, target) ==
    requester \in Thread
    /\ target \in Thread \ {requester}
    /\ Requester(<<"request", requester, target>>)

DeliverNeutralization(target) ==
    target \in Thread /\ Deliverer(<<"deliver", target>>)

Crash(t) ==
    t \in Thread /\ Crasher(<<"crash", t>>)

BeginRecovery(t) ==
    /\ t \in Thread
    /\ \/ NeutralizedRecoveryStarter(<<"neutralized-recovery", t>>)
       \/ CrashRecoveryStarter(<<"crash-recovery", t>>)

CompleteRecovery(t) ==
    t \in Thread /\ RecoveryCompleter(<<"complete-recovery", t>>)

AdvanceEpoch(t) ==
    t \in Thread /\ Advancer(<<"advance", t>>)

ReclaimRecord(t, r) ==
    t \in Thread /\ r \in Record /\ Reclaimer(<<"reclaim", t, r>>)

Bagged ==
    UNION {UNION {bags[t][e] : e \in Epochs} : t \in Thread}

Eligible(r) ==
    IF r \in Bagged
       THEN /\ phase[retireOwner[r]] \in {"quiescent", "active"}
            /\ globalEpoch >= retiredAt[r] + 2
            /\ \A t \in Thread : r \notin held[t]
       ELSE FALSE

TypeOK ==
    /\ phase \in [Thread -> Phases]
    /\ globalEpoch \in Epochs
    /\ incarnation \in [Thread -> 0..MaxIncarnation]
    /\ announcedEpoch \in [Thread -> Epochs]
    /\ announcedIncarnation \in [Thread -> 0..MaxIncarnation]
    /\ held \in [Thread -> SUBSET Record]
    /\ live \subseteq Record
    /\ bags \in [Thread -> [Epochs -> SUBSET Record]]
    /\ retiredAt \in [Record -> Epochs \cup {None}]
    /\ retireOwner \in [Record -> Thread \cup {None}]
    /\ pendingSignal \in [Thread -> BOOLEAN]
    /\ signalFrom \in [Thread -> Thread \cup {None}]
    /\ reclaimed \subseteq Record

LifecycleSafety ==
    /\ live \cap Bagged = {}
    /\ live \cap reclaimed = {}
    /\ Bagged \cap reclaimed = {}
    /\ live \cup Bagged \cup reclaimed = Record
    /\ \A t, u \in Thread :
          \A e, f \in Epochs :
              <<t, e>> # <<u, f>> => bags[t][e] \cap bags[u][f] = {}
    /\ \A r \in live :
          /\ retiredAt[r] = None
          /\ retireOwner[r] = None
    /\ \A t \in Thread :
          \A e \in Epochs :
              \A r \in bags[t][e] :
                  /\ retiredAt[r] = e
                  /\ retireOwner[r] = t
    /\ \A r \in reclaimed :
          /\ retiredAt[r] \in Epochs
          /\ retireOwner[r] \in Thread

ThreadSafety ==
    /\ \A t \in Thread :
          /\ phase[t] # "active" => held[t] = {}
          /\ phase[t] = "quiescent" =>
                /\ announcedIncarnation[t] = incarnation[t]
                /\ ~pendingSignal[t]
                /\ signalFrom[t] = None
          /\ announcedEpoch[t] <= globalEpoch
          /\ pendingSignal[t] =>
                /\ phase[t] = "active"
                /\ signalFrom[t] \in Thread \ {t}
          /\ phase[t] = "recovering" =>
                announcedIncarnation[t] < incarnation[t]
    /\ \A t \in Thread : held[t] \cap reclaimed = {}

Safety ==
    /\ TypeOK
    /\ LifecycleSafety
    /\ ThreadSafety

TransientProgress(t) ==
    [](phase[t] \in {"active", "neutralized", "recovering"}
       => <>(phase[t] \in {"quiescent", "crashed"}))

ReclamationProgress(r) ==
    []([]Eligible(r) => <>(r \in reclaimed))

Liveness ==
    /\ \A t \in Thread : TransientProgress(t)
    /\ \A r \in Record : ReclamationProgress(r)

=============================================================================
