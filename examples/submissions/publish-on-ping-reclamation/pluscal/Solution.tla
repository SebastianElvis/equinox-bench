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

UnfairEvents ==
    {<<"begin", t>> : t \in Thread}
    \cup {<<"protect", t, n>> : t \in Thread, n \in Node}
    \cup {<<"clear", t>> : t \in Thread}
    \cup {<<"end", t>> : t \in Thread}
    \cup {<<"retire", t, n>> : t \in Thread, n \in Node}
    \cup {<<"scan", t>> : t \in Thread}
Publishers == {<<"publish", target, requester>> :
                 target \in Thread, requester \in Thread}
Reclaimers == {<<"reclaim", t, n>> : t \in Thread, n \in Node}
Finishers == {<<"finish", t>> : t \in Thread}

(* --algorithm PublishOnPing {
variables phase = [t \in Thread |-> "idle"],
          live = Node,
          localReservation = [t \in Thread |-> None],
          sharedReservation = [t \in Thread |-> None],
          publishCounter = [t \in Thread |-> 0],
          retired = [t \in Thread |-> {}],
          owner = [n \in Node |-> None],
          freed = {},
          collectedCounter = [t \in Thread |-> [u \in Thread |-> 0]],
          awaiting = [t \in Thread |-> {}];

process (Actor \in UnfairEvents) {
ActorLoop:
  while (TRUE) {
    if (self[1] = "begin") {
      await phase[self[2]] = "idle";
      phase[self[2]] := "active";
      localReservation[self[2]] := None;
    } else if (self[1] = "protect") {
      await phase[self[2]] = "active" /\ self[3] \in live;
      localReservation[self[2]] := self[3];
    } else if (self[1] = "clear") {
      await phase[self[2]] = "active"
            /\ localReservation[self[2]] # None;
      localReservation[self[2]] := None;
    } else if (self[1] = "end") {
      await phase[self[2]] = "active";
      phase[self[2]] := "idle";
      localReservation[self[2]] := None;
    } else if (self[1] = "retire") {
      await phase[self[2]] = "active" /\ self[3] \in live;
      live := live \ {self[3]};
      retired[self[2]] := retired[self[2]] \cup {self[3]};
      owner[self[3]] := self[2];
    } else {
      await self[1] = "scan"
            /\ phase[self[2]] = "active"
            /\ retired[self[2]] \ freed # {}
            /\ \A u \in Thread :
                 publishCounter[u]
                 + Cardinality({r \in Thread :
                       phase[r] = "scanning" /\ u \in awaiting[r]})
                 + 1 <= MaxCounter;
      phase[self[2]] := "scanning";
      collectedCounter[self[2]] := publishCounter;
      sharedReservation[self[2]] := localReservation[self[2]];
      publishCounter[self[2]] := publishCounter[self[2]] + 1;
      awaiting[self[2]] := Thread \ {self[2]};
    };
  };
}

fair process (Publisher \in Publishers) {
PublishLoop:
  while (TRUE) {
    await self[2] # self[3]
          /\ phase[self[3]] = "scanning"
          /\ self[2] \in awaiting[self[3]]
          /\ publishCounter[self[2]] < MaxCounter
          /\ publishCounter[self[2]] + 1 >
               collectedCounter[self[3]][self[2]];
    sharedReservation[self[2]] := localReservation[self[2]];
    publishCounter[self[2]] := publishCounter[self[2]] + 1;
    awaiting[self[3]] := awaiting[self[3]] \ {self[2]};
  };
}

fair process (Reclaimer \in Reclaimers) {
ReclaimLoop:
  while (TRUE) {
    await phase[self[2]] = "scanning"
          /\ awaiting[self[2]] = {}
          /\ self[3] \in retired[self[2]] \ freed
          /\ self[3] \notin
               ({sharedReservation[t] : t \in Thread} \ {None});
    freed := freed \cup {self[3]};
  };
}

fair process (Finisher \in Finishers) {
FinishLoop:
  while (TRUE) {
    await phase[self[2]] = "scanning"
          /\ awaiting[self[2]] = {}
          /\ retired[self[2]] \ freed \subseteq
               ({sharedReservation[t] : t \in Thread} \ {None});
    phase[self[2]] := "active";
    awaiting[self[2]] := {};
  };
}
} *)
\* BEGIN TRANSLATION
VARIABLES phase, live, localReservation, sharedReservation, publishCounter, 
          retired, owner, freed, collectedCounter, awaiting

vars == << phase, live, localReservation, sharedReservation, publishCounter, 
           retired, owner, freed, collectedCounter, awaiting >>

ProcSet == (UnfairEvents) \cup (Publishers) \cup (Reclaimers) \cup (Finishers)

Init == (* Global variables *)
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

Actor(self) == /\ IF self[1] = "begin"
                     THEN /\ phase[self[2]] = "idle"
                          /\ phase' = [phase EXCEPT ![self[2]] = "active"]
                          /\ localReservation' = [localReservation EXCEPT ![self[2]] = None]
                          /\ UNCHANGED << live, sharedReservation, 
                                          publishCounter, retired, owner, 
                                          collectedCounter, awaiting >>
                     ELSE /\ IF self[1] = "protect"
                                THEN /\ phase[self[2]] = "active" /\ self[3] \in live
                                     /\ localReservation' = [localReservation EXCEPT ![self[2]] = self[3]]
                                     /\ UNCHANGED << phase, live, 
                                                     sharedReservation, 
                                                     publishCounter, retired, 
                                                     owner, collectedCounter, 
                                                     awaiting >>
                                ELSE /\ IF self[1] = "clear"
                                           THEN /\ phase[self[2]] = "active"
                                                   /\ localReservation[self[2]] # None
                                                /\ localReservation' = [localReservation EXCEPT ![self[2]] = None]
                                                /\ UNCHANGED << phase, live, 
                                                                sharedReservation, 
                                                                publishCounter, 
                                                                retired, owner, 
                                                                collectedCounter, 
                                                                awaiting >>
                                           ELSE /\ IF self[1] = "end"
                                                      THEN /\ phase[self[2]] = "active"
                                                           /\ phase' = [phase EXCEPT ![self[2]] = "idle"]
                                                           /\ localReservation' = [localReservation EXCEPT ![self[2]] = None]
                                                           /\ UNCHANGED << live, 
                                                                           sharedReservation, 
                                                                           publishCounter, 
                                                                           retired, 
                                                                           owner, 
                                                                           collectedCounter, 
                                                                           awaiting >>
                                                      ELSE /\ IF self[1] = "retire"
                                                                 THEN /\ phase[self[2]] = "active" /\ self[3] \in live
                                                                      /\ live' = live \ {self[3]}
                                                                      /\ retired' = [retired EXCEPT ![self[2]] = retired[self[2]] \cup {self[3]}]
                                                                      /\ owner' = [owner EXCEPT ![self[3]] = self[2]]
                                                                      /\ UNCHANGED << phase, 
                                                                                      sharedReservation, 
                                                                                      publishCounter, 
                                                                                      collectedCounter, 
                                                                                      awaiting >>
                                                                 ELSE /\ self[1] = "scan"
                                                                         /\ phase[self[2]] = "active"
                                                                         /\ retired[self[2]] \ freed # {}
                                                                         /\ \A u \in Thread :
                                                                              publishCounter[u]
                                                                              + Cardinality({r \in Thread :
                                                                                    phase[r] = "scanning" /\ u \in awaiting[r]})
                                                                              + 1 <= MaxCounter
                                                                      /\ phase' = [phase EXCEPT ![self[2]] = "scanning"]
                                                                      /\ collectedCounter' = [collectedCounter EXCEPT ![self[2]] = publishCounter]
                                                                      /\ sharedReservation' = [sharedReservation EXCEPT ![self[2]] = localReservation[self[2]]]
                                                                      /\ publishCounter' = [publishCounter EXCEPT ![self[2]] = publishCounter[self[2]] + 1]
                                                                      /\ awaiting' = [awaiting EXCEPT ![self[2]] = Thread \ {self[2]}]
                                                                      /\ UNCHANGED << live, 
                                                                                      retired, 
                                                                                      owner >>
                                                           /\ UNCHANGED localReservation
               /\ freed' = freed

Publisher(self) == /\ self[2] # self[3]
                      /\ phase[self[3]] = "scanning"
                      /\ self[2] \in awaiting[self[3]]
                      /\ publishCounter[self[2]] < MaxCounter
                      /\ publishCounter[self[2]] + 1 >
                           collectedCounter[self[3]][self[2]]
                   /\ sharedReservation' = [sharedReservation EXCEPT ![self[2]] = localReservation[self[2]]]
                   /\ publishCounter' = [publishCounter EXCEPT ![self[2]] = publishCounter[self[2]] + 1]
                   /\ awaiting' = [awaiting EXCEPT ![self[3]] = awaiting[self[3]] \ {self[2]}]
                   /\ UNCHANGED << phase, live, localReservation, retired, 
                                   owner, freed, collectedCounter >>

Reclaimer(self) == /\ phase[self[2]] = "scanning"
                      /\ awaiting[self[2]] = {}
                      /\ self[3] \in retired[self[2]] \ freed
                      /\ self[3] \notin
                           ({sharedReservation[t] : t \in Thread} \ {None})
                   /\ freed' = (freed \cup {self[3]})
                   /\ UNCHANGED << phase, live, localReservation, 
                                   sharedReservation, publishCounter, retired, 
                                   owner, collectedCounter, awaiting >>

Finisher(self) == /\ phase[self[2]] = "scanning"
                     /\ awaiting[self[2]] = {}
                     /\ retired[self[2]] \ freed \subseteq
                          ({sharedReservation[t] : t \in Thread} \ {None})
                  /\ phase' = [phase EXCEPT ![self[2]] = "active"]
                  /\ awaiting' = [awaiting EXCEPT ![self[2]] = {}]
                  /\ UNCHANGED << live, localReservation, sharedReservation, 
                                  publishCounter, retired, owner, freed, 
                                  collectedCounter >>

Next == (\E self \in UnfairEvents: Actor(self))
           \/ (\E self \in Publishers: Publisher(self))
           \/ (\E self \in Reclaimers: Reclaimer(self))
           \/ (\E self \in Finishers: Finisher(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Publishers : WF_vars(Publisher(self))
        /\ \A self \in Reclaimers : WF_vars(Reclaimer(self))
        /\ \A self \in Finishers : WF_vars(Finisher(self))

\* END TRANSLATION

\* The declarations below expose the exact benchmark action API. Each is the
\* projected single-step relation generated from the corresponding PlusCal
\* branch above; the translated Next operator is authoritative.

BeginOperation(t) ==
    /\ phase[t] = "idle"
    /\ phase' = [phase EXCEPT ![t] = "active"]
    /\ localReservation' = [localReservation EXCEPT ![t] = None]
    /\ UNCHANGED <<live, sharedReservation, publishCounter, retired,
                   owner, freed, collectedCounter, awaiting>>

Protect(t, n) ==
    /\ phase[t] = "active" /\ n \in live
    /\ localReservation' = [localReservation EXCEPT ![t] = n]
    /\ UNCHANGED <<phase, live, sharedReservation, publishCounter, retired,
                   owner, freed, collectedCounter, awaiting>>

ClearReservation(t) ==
    /\ phase[t] = "active" /\ localReservation[t] # None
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
    /\ phase[t] = "active" /\ n \in live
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
    /\ phase[t] = "active" /\ retired[t] \ freed # {}
    /\ RoomForAnotherScan
    /\ phase' = [phase EXCEPT ![t] = "scanning"]
    /\ collectedCounter' = [collectedCounter EXCEPT ![t] = publishCounter]
    /\ sharedReservation' = [sharedReservation EXCEPT ![t] = localReservation[t]]
    /\ publishCounter' = [publishCounter EXCEPT ![t] = @ + 1]
    /\ awaiting' = [awaiting EXCEPT ![t] = Thread \ {t}]
    /\ UNCHANGED <<live, localReservation, retired, owner, freed>>

PublishOnPing(target, requester) ==
    /\ target # requester /\ phase[requester] = "scanning"
    /\ target \in awaiting[requester]
    /\ publishCounter[target] < MaxCounter
    /\ publishCounter[target] + 1 > collectedCounter[requester][target]
    /\ sharedReservation' = [sharedReservation EXCEPT ![target] = localReservation[target]]
    /\ publishCounter' = [publishCounter EXCEPT ![target] = @ + 1]
    /\ awaiting' = [awaiting EXCEPT ![requester] = @ \ {target}]
    /\ UNCHANGED <<phase, live, localReservation, retired,
                   owner, freed, collectedCounter>>

Published == {sharedReservation[t] : t \in Thread} \ {None}

Reclaim(t, n) ==
    /\ phase[t] = "scanning" /\ awaiting[t] = {}
    /\ n \in retired[t] \ freed /\ n \notin Published
    /\ freed' = freed \cup {n}
    /\ UNCHANGED <<phase, live, localReservation, sharedReservation,
                   publishCounter, retired, owner, collectedCounter, awaiting>>

FinishScan(t) ==
    /\ phase[t] = "scanning" /\ awaiting[t] = {}
    /\ retired[t] \ freed \subseteq Published
    /\ phase' = [phase EXCEPT ![t] = "active"]
    /\ awaiting' = [awaiting EXCEPT ![t] = {}]
    /\ UNCHANGED <<live, localReservation, sharedReservation,
                   publishCounter, retired, owner, freed, collectedCounter>>

RetiredNodes == UNION {retired[t] : t \in Thread}

TypeOK ==
    /\ phase \in [Thread -> Phase] /\ live \subseteq Node
    /\ localReservation \in [Thread -> MaybeNode]
    /\ sharedReservation \in [Thread -> MaybeNode]
    /\ publishCounter \in [Thread -> Counter]
    /\ retired \in [Thread -> SUBSET Node]
    /\ owner \in [Node -> Thread \cup {None}] /\ freed \subseteq Node
    /\ collectedCounter \in [Thread -> [Thread -> Counter]]
    /\ awaiting \in [Thread -> SUBSET Thread]

Lifecycle ==
    /\ live \cap RetiredNodes = {} /\ live \cap freed = {}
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
ScanProgress == \A t \in Thread : [](phase[t] = "scanning" => <>(phase[t] = "active"))
ReclaimProgress ==
    \A t \in Thread, n \in Node :
      [](/\ phase[t] = "scanning" /\ awaiting[t] = {}
         /\ n \in retired[t] \ freed /\ n \notin Published
         => <>(n \in freed))
Liveness == ScanProgress /\ ReclaimProgress

=============================================================================
