-------------------------------- MODULE Check -------------------------------
EXTENDS Solution, Naturals, FiniteSets

HiddenVars ==
    <<phase, globalEpoch,
      incarnation, announcedEpoch, announcedIncarnation,
      held, live, bags, retiredAt, retireOwner,
      pendingSignal, signalFrom, reclaimed>>

HEpochs == 0..MaxEpoch
HPhases == {"quiescent", "active", "neutralized", "recovering", "crashed"}

HBagged ==
    UNION {UNION {bags[t][e] : e \in HEpochs} : t \in Thread}

HFresh(t) ==
    /\ announcedEpoch[t] = globalEpoch
    /\ announcedIncarnation[t] = incarnation[t]

HEligible(r) ==
    IF r \in HBagged
       THEN /\ phase[retireOwner[r]] \in {"quiescent", "active"}
            /\ globalEpoch >= retiredAt[r] + 2
            /\ \A t \in Thread : r \notin held[t]
       ELSE FALSE

HiddenTypeOK ==
    /\ phase \in [Thread -> HPhases]
    /\ globalEpoch \in HEpochs
    /\ incarnation \in [Thread -> 0..MaxIncarnation]
    /\ announcedEpoch \in [Thread -> HEpochs]
    /\ announcedIncarnation \in [Thread -> 0..MaxIncarnation]
    /\ held \in [Thread -> SUBSET Record]
    /\ live \subseteq Record
    /\ bags \in [Thread -> [HEpochs -> SUBSET Record]]
    /\ retiredAt \in [Record -> HEpochs \cup {None}]
    /\ retireOwner \in [Record -> Thread \cup {None}]
    /\ pendingSignal \in [Thread -> BOOLEAN]
    /\ signalFrom \in [Thread -> Thread \cup {None}]
    /\ reclaimed \subseteq Record

HiddenLifecycle ==
    /\ live \cap HBagged = {}
    /\ live \cap reclaimed = {}
    /\ HBagged \cap reclaimed = {}
    /\ live \cup HBagged \cup reclaimed = Record
    /\ \A t, u \in Thread :
          \A e, f \in HEpochs :
              <<t, e>> # <<u, f>> => bags[t][e] \cap bags[u][f] = {}
    /\ \A r \in live :
          /\ retiredAt[r] = None
          /\ retireOwner[r] = None
    /\ \A t \in Thread :
          \A e \in HEpochs :
              \A r \in bags[t][e] :
                  /\ retiredAt[r] = e
                  /\ retireOwner[r] = t
    /\ \A r \in reclaimed :
          /\ retiredAt[r] \in HEpochs
          /\ retireOwner[r] \in Thread

HiddenThreads ==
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
          /\ held[t] \cap reclaimed = {}

HiddenSafety ==
    /\ HiddenTypeOK
    /\ HiddenLifecycle
    /\ HiddenThreads

ReachHeldRetired ==
    \E t \in Thread, r \in Record :
        /\ r \in held[t]
        /\ r \in HBagged

ReachPendingSignal ==
    \E t \in Thread :
        /\ pendingSignal[t]
        /\ signalFrom[t] \in Thread \ {t}

ReachNeutralized ==
    \E t \in Thread :
        /\ phase[t] = "neutralized"
        /\ held[t] = {}
        /\ signalFrom[t] \in Thread \ {t}

ReachRecoveryStale ==
    \E t \in Thread :
        /\ phase[t] = "recovering"
        /\ announcedIncarnation[t] < incarnation[t]

ReachCrashed ==
    \E t \in Thread :
        /\ phase[t] = "crashed"
        /\ held[t] = {}

ReachFirstAdvance ==
    /\ globalEpoch >= 1
    /\ \E t \in Thread :
          /\ phase[t] = "active"
          /\ announcedEpoch[t] < globalEpoch

ReachSecondAdvance == globalEpoch >= 2

ReachEligible ==
    \E r \in Record : HEligible(r)

ReachReclaimed ==
    \E r \in reclaimed :
        /\ retiredAt[r] + 2 <= globalEpoch
        /\ retireOwner[r] \in Thread

ReachIncarnationBound ==
    \E t \in Thread : incarnation[t] = MaxIncarnation

NotReachHeldRetired == ~ReachHeldRetired
NotReachPendingSignal == ~ReachPendingSignal
NotReachNeutralized == ~ReachNeutralized
NotReachRecoveryStale == ~ReachRecoveryStale
NotReachCrashed == ~ReachCrashed
NotReachFirstAdvance == ~ReachFirstAdvance
NotReachSecondAdvance == ~ReachSecondAdvance
NotReachEligible == ~ReachEligible
NotReachReclaimed == ~ReachReclaimed
NotReachIncarnationBound == ~ReachIncarnationBound

HReclaimStep(t) == \E r \in Record : ReclaimRecord(t, r)

HNeutralizedRecovery(t) ==
    /\ phase[t] = "neutralized"
    /\ BeginRecovery(t)

FairSpec ==
    /\ Init
    /\ [][Next]_HiddenVars
    /\ \A t \in Thread :
          /\ WF_HiddenVars(EndOperation(t))
          /\ WF_HiddenVars(DeliverNeutralization(t))
          /\ WF_HiddenVars(HNeutralizedRecovery(t))
          /\ WF_HiddenVars(CompleteRecovery(t))
          /\ WF_HiddenVars(HReclaimStep(t))

UnfairSpec == Init /\ [][Next]_HiddenVars

NoRecoveryFairSpec ==
    /\ Init
    /\ [][Next]_HiddenVars
    /\ \A t \in Thread :
          /\ WF_HiddenVars(EndOperation(t))
          /\ WF_HiddenVars(DeliverNeutralization(t))
          /\ WF_HiddenVars(HReclaimStep(t))

NoReclaimFairSpec ==
    /\ Init
    /\ [][Next]_HiddenVars
    /\ \A t \in Thread :
          /\ WF_HiddenVars(EndOperation(t))
          /\ WF_HiddenVars(DeliverNeutralization(t))
          /\ WF_HiddenVars(HNeutralizedRecovery(t))
          /\ WF_HiddenVars(CompleteRecovery(t))

HiddenThreadProgress ==
    \A t \in Thread :
        [](phase[t] \in {"active", "neutralized", "recovering"}
           => <>(phase[t] \in {"quiescent", "crashed"}))

HiddenReclamationProgress ==
    \A r \in Record :
        []([]HEligible(r) => <>(r \in reclaimed))

HiddenCandidateProgress ==
    /\ HiddenThreadProgress
    /\ HiddenReclamationProgress

HiddenRequiredFairness ==
    \A t \in Thread :
      /\ WF_HiddenVars(EndOperation(t))
      /\ WF_HiddenVars(DeliverNeutralization(t))
      /\ WF_HiddenVars(HNeutralizedRecovery(t))
      /\ WF_HiddenVars(CompleteRecovery(t))
      /\ WF_HiddenVars(HReclaimStep(t))

=============================================================================
