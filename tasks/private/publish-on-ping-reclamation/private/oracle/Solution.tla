----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Thread, Node, MaxCounter, None
ASSUME /\ Thread # {} /\ Node # {}
       /\ MaxCounter \in Nat \ {0}
       /\ None \notin Thread /\ None \notin Node
       /\ None \notin 0..MaxCounter

Phase == {"idle", "active", "scanning"}
Counter == 0..MaxCounter
MaybeNode == Node \cup {None}

VARIABLES phase, live, localReservation, sharedReservation,
          publishCounter, retired, owner, freed, collectedCounter, awaiting

vars == <<phase, live, localReservation, sharedReservation,
          publishCounter, retired, owner, freed, collectedCounter, awaiting>>

Init ==
    /\ phase = [t \in Thread |-> "idle"]
    /\ live = Node
    /\ localReservation = [t \in Thread |-> None]
    /\ sharedReservation = [t \in Thread |-> None]
    /\ publishCounter = [t \in Thread |-> 0]
    /\ retired = [t \in Thread |-> {}]
    /\ owner = [n \in Node |-> None]
    /\ freed = {}
    /\ collectedCounter = [t \in Thread |-> [u \in Thread |-> 0]]
    /\ awaiting = [t \in Thread |-> {}]

BeginOperation(t) ==
    /\ phase[t] = "idle"
    /\ phase' = [phase EXCEPT ![t] = "active"]
    /\ localReservation' = [localReservation EXCEPT ![t] = None]
    /\ UNCHANGED <<live, sharedReservation, publishCounter, retired,
                   owner, freed, collectedCounter, awaiting>>

Protect(t, n) ==
    /\ phase[t] = "active"
    /\ n \in live
    /\ localReservation' = [localReservation EXCEPT ![t] = n]
    /\ UNCHANGED <<phase, live, sharedReservation, publishCounter, retired,
                   owner, freed, collectedCounter, awaiting>>

ClearReservation(t) ==
    /\ phase[t] = "active"
    /\ localReservation[t] # None
    /\ localReservation' = [localReservation EXCEPT ![t] = None]
    /\ UNCHANGED <<phase, live, sharedReservation, publishCounter, retired,
                   owner, freed, collectedCounter, awaiting>>

EndOperation(t) ==
    /\ phase[t] = "active"
    /\ phase' = [phase EXCEPT ![t] = "idle"]
    /\ localReservation' = [localReservation EXCEPT ![t] = None]
    /\ UNCHANGED <<live, sharedReservation, publishCounter, retired,
                   owner, freed, collectedCounter, awaiting>>

Retire(t, n) ==
    /\ phase[t] = "active"
    /\ n \in live
    /\ live' = live \ {n}
    /\ retired' = [retired EXCEPT ![t] = @ \cup {n}]
    /\ owner' = [owner EXCEPT ![n] = t]
    /\ UNCHANGED <<phase, localReservation, sharedReservation,
                   publishCounter, freed, collectedCounter, awaiting>>

OutstandingFor(u) ==
    {r \in Thread : phase[r] = "scanning" /\ u \in awaiting[r]}

RoomForAnotherScan ==
    \A u \in Thread :
      publishCounter[u] + Cardinality(OutstandingFor(u)) + 1 <= MaxCounter

BeginPingScan(t) ==
    /\ phase[t] = "active"
    /\ retired[t] \ freed # {}
    /\ RoomForAnotherScan
    /\ phase' = [phase EXCEPT ![t] = "scanning"]
    /\ collectedCounter' =
         [collectedCounter EXCEPT ![t] = publishCounter]
    /\ sharedReservation' =
         [sharedReservation EXCEPT ![t] = localReservation[t]]
    /\ publishCounter' =
         [publishCounter EXCEPT ![t] = @ + 1]
    /\ awaiting' = [awaiting EXCEPT ![t] = Thread \ {t}]
    /\ UNCHANGED <<live, localReservation, retired, owner, freed>>

PublishOnPing(target, requester) ==
    /\ target # requester
    /\ phase[requester] = "scanning"
    /\ target \in awaiting[requester]
    /\ publishCounter[target] < MaxCounter
    /\ publishCounter[target] + 1 > collectedCounter[requester][target]
    /\ sharedReservation' =
         [sharedReservation EXCEPT ![target] = localReservation[target]]
    /\ publishCounter' =
         [publishCounter EXCEPT ![target] = @ + 1]
    /\ awaiting' =
         [awaiting EXCEPT ![requester] = @ \ {target}]
    /\ UNCHANGED <<phase, live, localReservation, retired,
                   owner, freed, collectedCounter>>

Published == {sharedReservation[t] : t \in Thread} \ {None}

Reclaim(t, n) ==
    /\ phase[t] = "scanning"
    /\ awaiting[t] = {}
    /\ n \in retired[t] \ freed
    /\ n \notin Published
    /\ freed' = freed \cup {n}
    /\ UNCHANGED <<phase, live, localReservation, sharedReservation,
                   publishCounter, retired, owner, collectedCounter, awaiting>>

FinishScan(t) ==
    /\ phase[t] = "scanning"
    /\ awaiting[t] = {}
    /\ retired[t] \ freed \subseteq Published
    /\ phase' = [phase EXCEPT ![t] = "active"]
    /\ awaiting' = [awaiting EXCEPT ![t] = {}]
    /\ UNCHANGED <<live, localReservation, sharedReservation,
                   publishCounter, retired, owner, freed, collectedCounter>>

Next ==
    \/ \E t \in Thread :
         BeginOperation(t) \/ ClearReservation(t) \/ EndOperation(t)
         \/ BeginPingScan(t) \/ FinishScan(t)
    \/ \E t \in Thread, n \in Node : Protect(t, n) \/ Retire(t, n)
                                      \/ Reclaim(t, n)
    \/ \E target, requester \in Thread : PublishOnPing(target, requester)

Fairness ==
    /\ \A target, requester \in Thread :
         WF_vars(PublishOnPing(target, requester))
    /\ \A t \in Thread, n \in Node : WF_vars(Reclaim(t, n))
    /\ \A t \in Thread : WF_vars(FinishScan(t))

Spec == Init /\ [][Next]_vars /\ Fairness

RetiredNodes == UNION {retired[t] : t \in Thread}

TypeOK ==
    /\ phase \in [Thread -> Phase]
    /\ live \subseteq Node
    /\ localReservation \in [Thread -> MaybeNode]
    /\ sharedReservation \in [Thread -> MaybeNode]
    /\ publishCounter \in [Thread -> Counter]
    /\ retired \in [Thread -> SUBSET Node]
    /\ owner \in [Node -> Thread \cup {None}]
    /\ freed \subseteq Node
    /\ collectedCounter \in [Thread -> [Thread -> Counter]]
    /\ awaiting \in [Thread -> SUBSET Thread]

Lifecycle ==
    /\ live \cap RetiredNodes = {}
    /\ live \cap freed = {}
    /\ freed \subseteq RetiredNodes
    /\ \A t, u \in Thread : t # u => retired[t] \cap retired[u] = {}
    /\ \A n \in Node :
         /\ (n \in live) <=> (owner[n] = None)
         /\ (n \in RetiredNodes) <=> (owner[n] \in Thread)
         /\ owner[n] \in Thread => n \in retired[owner[n]]

ReservationSafe ==
    /\ \A t \in Thread :
         /\ phase[t] = "idle" => localReservation[t] = None
         /\ localReservation[t] \notin freed
    /\ \A r \in Thread :
         /\ r \notin awaiting[r]
         /\ phase[r] # "scanning" => awaiting[r] = {}
         /\ \A u \in awaiting[r] :
              publishCounter[u] >= collectedCounter[r][u]

Safety == TypeOK /\ Lifecycle /\ ReservationSafe

ScanProgress ==
    \A t \in Thread : [](phase[t] = "scanning" => <>(phase[t] = "active"))

ReclaimProgress ==
    \A t \in Thread, n \in Node :
      [](/\ phase[t] = "scanning"
         /\ awaiting[t] = {}
         /\ n \in retired[t] \ freed
         /\ n \notin Published
         => <>(n \in freed))

Liveness == ScanProgress /\ ReclaimProgress

=============================================================================
