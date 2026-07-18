------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANTS Thread, Record, MaxEpoch, MaxIncarnation, None

ASSUME /\ Thread # {}
       /\ Record # {}
       /\ MaxEpoch \in Nat \ {0}
       /\ MaxIncarnation \in Nat \ {0}
       /\ None \notin Thread \cup Record \cup (0..MaxEpoch)

VARIABLES phase, globalEpoch,
          incarnation, announcedEpoch, announcedIncarnation,
          held, live, bags, retiredAt, retireOwner,
          pendingSignal, signalFrom, reclaimed

vars ==
    <<phase, globalEpoch,
      incarnation, announcedEpoch, announcedIncarnation,
      held, live, bags, retiredAt, retireOwner,
      pendingSignal, signalFrom, reclaimed>>

Epochs == 0..MaxEpoch
Phases == {"quiescent", "active", "neutralized", "recovering", "crashed"}

SetAt(f, key, value) == [f EXCEPT ![key] = value]

Bagged ==
    UNION {UNION {bags[t][e] : e \in Epochs} : t \in Thread}

FreshAnnouncement(t) ==
    /\ announcedEpoch[t] = globalEpoch
    /\ announcedIncarnation[t] = incarnation[t]

ReadyForAdvance(t) ==
    \/ phase[t] \in {"quiescent", "neutralized", "crashed"}
    \/ /\ phase[t] = "active"
       /\ FreshAnnouncement(t)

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

Init ==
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

BeginOperation(t) ==
    /\ t \in Thread
    /\ phase[t] = "quiescent"
    /\ phase' = SetAt(phase, t, "active")
    /\ announcedEpoch' = SetAt(announcedEpoch, t, globalEpoch)
    /\ announcedIncarnation' =
          SetAt(announcedIncarnation, t, incarnation[t])
    /\ held' = SetAt(held, t, {})
    /\ UNCHANGED
          <<globalEpoch, incarnation, live, bags, retiredAt, retireOwner,
            pendingSignal, signalFrom, reclaimed>>

AcquireRecord(t, r) ==
    /\ t \in Thread
    /\ r \in Record
    /\ phase[t] = "active"
    /\ r \in live
    /\ held' = SetAt(held, t, held[t] \cup {r})
    /\ UNCHANGED
          <<phase, globalEpoch, incarnation,
            announcedEpoch, announcedIncarnation,
            live, bags, retiredAt, retireOwner,
            pendingSignal, signalFrom, reclaimed>>

RetireRecord(t, r) ==
    /\ t \in Thread
    /\ r \in Record
    /\ phase[t] = "active"
    /\ r \in live
    /\ live' = live \ {r}
    /\ bags' =
          [bags EXCEPT ![t][globalEpoch] =
              @ \cup {r}]
    /\ retiredAt' = SetAt(retiredAt, r, globalEpoch)
    /\ retireOwner' = SetAt(retireOwner, r, t)
    /\ UNCHANGED
          <<phase, globalEpoch, incarnation,
            announcedEpoch, announcedIncarnation, held,
            pendingSignal, signalFrom, reclaimed>>

EndOperation(t) ==
    /\ t \in Thread
    /\ phase[t] = "active"
    /\ phase' = SetAt(phase, t, "quiescent")
    /\ held' = SetAt(held, t, {})
    /\ announcedEpoch' = SetAt(announcedEpoch, t, globalEpoch)
    /\ announcedIncarnation' =
          SetAt(announcedIncarnation, t, incarnation[t])
    /\ pendingSignal' = SetAt(pendingSignal, t, FALSE)
    /\ signalFrom' = SetAt(signalFrom, t, None)
    /\ UNCHANGED
          <<globalEpoch, incarnation, live, bags, retiredAt, retireOwner,
            reclaimed>>

RequestNeutralization(requester, target) ==
    /\ requester \in Thread
    /\ target \in Thread \ {requester}
    /\ phase[requester] = "active"
    /\ phase[target] = "active"
    /\ incarnation[target] < MaxIncarnation
    /\ ~pendingSignal[target]
    /\ ~FreshAnnouncement(target)
    /\ pendingSignal' = SetAt(pendingSignal, target, TRUE)
    /\ signalFrom' = SetAt(signalFrom, target, requester)
    /\ UNCHANGED
          <<phase, globalEpoch, incarnation,
            announcedEpoch, announcedIncarnation, held,
            live, bags, retiredAt, retireOwner, reclaimed>>

DeliverNeutralization(target) ==
    /\ target \in Thread
    /\ phase[target] = "active"
    /\ pendingSignal[target]
    /\ phase' = SetAt(phase, target, "neutralized")
    /\ held' = SetAt(held, target, {})
    /\ pendingSignal' = SetAt(pendingSignal, target, FALSE)
    /\ UNCHANGED
          <<globalEpoch, incarnation,
            announcedEpoch, announcedIncarnation,
            live, bags, retiredAt, retireOwner,
            signalFrom, reclaimed>>

Crash(t) ==
    /\ t \in Thread
    /\ phase[t] \in {"active", "recovering"}
    /\ phase' = SetAt(phase, t, "crashed")
    /\ held' = SetAt(held, t, {})
    /\ pendingSignal' = SetAt(pendingSignal, t, FALSE)
    /\ UNCHANGED
          <<globalEpoch, incarnation,
            announcedEpoch, announcedIncarnation,
            live, bags, retiredAt, retireOwner,
            signalFrom, reclaimed>>

BeginRecovery(t) ==
    /\ t \in Thread
    /\ phase[t] \in {"neutralized", "crashed"}
    /\ incarnation[t] < MaxIncarnation
    /\ phase' = SetAt(phase, t, "recovering")
    /\ incarnation' = SetAt(incarnation, t, incarnation[t] + 1)
    /\ held' = SetAt(held, t, {})
    /\ announcedEpoch' = SetAt(announcedEpoch, t, globalEpoch)
    /\ announcedIncarnation' =
          SetAt(announcedIncarnation, t, incarnation[t] + 1)
    /\ UNCHANGED
          <<globalEpoch,
            live, bags, retiredAt, retireOwner,
            pendingSignal, signalFrom, reclaimed>>

CompleteRecovery(t) ==
    /\ t \in Thread
    /\ phase[t] = "recovering"
    /\ phase' = SetAt(phase, t, "quiescent")
    /\ held' = SetAt(held, t, {})
    /\ announcedEpoch' = SetAt(announcedEpoch, t, globalEpoch)
    /\ announcedIncarnation' =
          SetAt(announcedIncarnation, t, incarnation[t])
    /\ pendingSignal' = SetAt(pendingSignal, t, FALSE)
    /\ signalFrom' = SetAt(signalFrom, t, None)
    /\ UNCHANGED
          <<globalEpoch, incarnation, live, bags, retiredAt, retireOwner,
            reclaimed>>

AdvanceEpoch(t) ==
    /\ t \in Thread
    /\ phase[t] = "active"
    /\ globalEpoch < MaxEpoch
    /\ \A u \in Thread : ReadyForAdvance(u)
    /\ globalEpoch' = globalEpoch + 1
    /\ UNCHANGED
          <<phase, incarnation, announcedEpoch, announcedIncarnation,
            held, live, bags, retiredAt, retireOwner,
            pendingSignal, signalFrom, reclaimed>>

ReclaimRecord(t, r) ==
    /\ t \in Thread
    /\ r \in Record
    /\ phase[t] \in {"quiescent", "active"}
    /\ retireOwner[r] = t
    /\ r \in bags[t][retiredAt[r]]
    /\ Eligible(r)
    /\ bags' =
          [bags EXCEPT ![t][retiredAt[r]] =
              @ \ {r}]
    /\ reclaimed' = reclaimed \cup {r}
    /\ UNCHANGED
          <<phase, globalEpoch, incarnation,
            announcedEpoch, announcedIncarnation, held,
            live, retiredAt, retireOwner,
            pendingSignal, signalFrom>>

Next ==
    \/ \E t \in Thread : BeginOperation(t)
    \/ \E t \in Thread, r \in Record : AcquireRecord(t, r)
    \/ \E t \in Thread, r \in Record : RetireRecord(t, r)
    \/ \E t \in Thread : EndOperation(t)
    \/ \E requester, target \in Thread :
          RequestNeutralization(requester, target)
    \/ \E t \in Thread : DeliverNeutralization(t)
    \/ \E t \in Thread : Crash(t)
    \/ \E t \in Thread : BeginRecovery(t)
    \/ \E t \in Thread : CompleteRecovery(t)
    \/ \E t \in Thread : AdvanceEpoch(t)
    \/ \E t \in Thread, r \in Record : ReclaimRecord(t, r)

ReclaimStep(t) == \E r \in Record : ReclaimRecord(t, r)

NeutralizedRecovery(t) ==
    /\ phase[t] = "neutralized"
    /\ BeginRecovery(t)

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A t \in Thread :
          /\ WF_vars(EndOperation(t))
          /\ WF_vars(DeliverNeutralization(t))
          /\ WF_vars(NeutralizedRecovery(t))
          /\ WF_vars(CompleteRecovery(t))
          /\ WF_vars(ReclaimStep(t))

TransientProgress(t) ==
    [](phase[t] \in {"active", "neutralized", "recovering"}
       => <>(phase[t] \in {"quiescent", "crashed"}))

ReclamationProgress(r) ==
    []([]Eligible(r) => <>(r \in reclaimed))

Liveness ==
    /\ \A t \in Thread : TransientProgress(t)
    /\ \A r \in Record : ReclamationProgress(r)

=============================================================================
