------------------------------- MODULE Check -------------------------------
EXTENDS Solution

Obs == <<phase, live, localReservation, sharedReservation,
         publishCounter, retired, owner, freed, collectedCounter, awaiting>>

RetiredNodesHidden == UNION {retired[t] : t \in Thread}
HiddenPublished == {sharedReservation[t] : t \in Thread} \ {None}

HiddenSafety ==
    /\ TypeOK
    /\ live \cap RetiredNodesHidden = {}
    /\ freed \subseteq RetiredNodesHidden
    /\ \A t, u \in Thread : t # u => retired[t] \cap retired[u] = {}
    /\ \A n \in Node :
         /\ owner[n] = None <=> n \in live
         /\ owner[n] \in Thread => n \in retired[owner[n]]
    /\ \A t \in Thread :
         /\ localReservation[t] \notin freed
         /\ phase[t] = "idle" => localReservation[t] = None
         /\ t \notin awaiting[t]
         /\ phase[t] # "scanning" => awaiting[t] = {}
         /\ \A u \in awaiting[t] :
              publishCounter[u] >= collectedCounter[t][u]

ActiveExists == \E t \in Thread : phase[t] = "active"
PrivateOnlyExists ==
    \E t \in Thread :
      localReservation[t] \in Node /\ sharedReservation[t] # localReservation[t]
RetiredExists == RetiredNodesHidden # {}
ScanningExists == \E t \in Thread : phase[t] = "scanning"
AwaitingExists == \E t \in Thread : awaiting[t] # {}
PublishedAfterPingExists ==
    \E requester, target \in Thread :
      /\ phase[requester] = "scanning"
      /\ target \notin awaiting[requester]
      /\ target # requester
      /\ publishCounter[target] > collectedCounter[requester][target]
ProtectedRetiredExists ==
    \E t \in Thread, n \in Node :
      /\ phase[t] = "scanning" /\ awaiting[t] = {}
      /\ n \in retired[t] \ freed /\ n \in HiddenPublished
FreedExists == freed # {}

NoActive == ~ActiveExists
NoPrivateOnly == ~PrivateOnlyExists
NoRetired == ~RetiredExists
NoScanning == ~ScanningExists
NoAwaiting == ~AwaitingExists
NoPublishedAfterPing == ~PublishedAfterPingExists
NoProtectedRetired == ~ProtectedRetiredExists
NoFreed == ~FreedExists

HiddenScanProgress ==
    \A t \in Thread : [](phase[t] = "scanning" => <>(phase[t] = "active"))

HiddenReclaimProgress ==
    \A t \in Thread, n \in Node :
      [](/\ phase[t] = "scanning" /\ awaiting[t] = {}
         /\ n \in retired[t] \ freed /\ n \notin HiddenPublished
         => <>(n \in freed))

HiddenLiveness == HiddenScanProgress /\ HiddenReclaimProgress

HiddenRequiredFairness ==
    /\ \A target, requester \in Thread :
         WF_Obs(PublishOnPing(target, requester))
    /\ \A t \in Thread, n \in Node : WF_Obs(Reclaim(t, n))
    /\ \A t \in Thread : WF_Obs(FinishScan(t))

UnfairSpec == Init /\ [][Next]_Obs

NoPublishFairness ==
    /\ \A t \in Thread, n \in Node : WF_Obs(Reclaim(t, n))
    /\ \A t \in Thread : WF_Obs(FinishScan(t))
NoPublishSpec == Init /\ [][Next]_Obs /\ NoPublishFairness

NoReclaimFairness ==
    /\ \A target, requester \in Thread :
         WF_Obs(PublishOnPing(target, requester))
    /\ \A t \in Thread : WF_Obs(FinishScan(t))
NoReclaimSpec == Init /\ [][Next]_Obs /\ NoReclaimFairness

NoFinishFairness ==
    /\ \A target, requester \in Thread :
         WF_Obs(PublishOnPing(target, requester))
    /\ \A t \in Thread, n \in Node : WF_Obs(Reclaim(t, n))
NoFinishSpec == Init /\ [][Next]_Obs /\ NoFinishFairness

=============================================================================
