------------------------------- MODULE Check -------------------------------
EXTENDS Solution

Obs == <<head, phase, observed, hazard, retired, freed, scanProtected>>

HiddenSafety ==
    /\ TypeOK
    /\ freed \subseteq retired
    /\ retired \cap {head} = {}
    /\ \A t \in Thread :
         /\ phase[t] = "idle" => hazard[t] = Null
         /\ phase[t] \in {"reading", "validating", "using"} =>
              observed[t] \in Node
         /\ phase[t] = "using" =>
              /\ observed[t] \notin freed
              /\ hazard[t] = observed[t]
         /\ phase[t] = "scanning" => scanProtected[t] \subseteq Node

UsingExists == \E t \in Thread : phase[t] = "using"
ScanningExists == \E t \in Thread : phase[t] = "scanning"
ProtectedScanExists ==
    \E t \in Thread : /\ phase[t] = "scanning" /\ scanProtected[t] # {}
FreedExists == freed # {}
LatePublishExists ==
    \E t \in Thread :
      /\ phase[t] = "validating"
      /\ observed[t] \in freed

NoUsing == ~UsingExists
NoScanning == ~ScanningExists
NoProtectedScan == ~ProtectedScanExists
NoFreed == ~FreedExists
NoLatePublish == ~LatePublishExists

HiddenActiveReclaimerProgress ==
    \A t \in Thread :
      [](/\ phase[t] \in {"retiring", "scanning"}
         /\ <>[](\A n \in retired :
                    \A u \in Thread : hazard[u] # n)
         => <>(phase[t] = "idle"))

HiddenEventuallyUnprotectedFreed ==
    \A n \in Node :
      [](/\ n \in retired
         /\ <>[](\A t \in Thread : hazard[t] # n)
         => <>(n \in freed))

HiddenLiveness ==
    HiddenActiveReclaimerProgress /\ HiddenEventuallyUnprotectedFreed

HiddenRequiredFairness ==
    /\ \A t \in Thread :
         /\ WF_Obs(BeginScan(t))
         /\ WF_Obs(FinishScan(t))
    /\ \A t \in Thread, n \in Node : WF_Obs(Reclaim(t, n))

UnfairSpec == Init /\ [][Next]_Obs

NoBeginScanFairness ==
    /\ \A t \in Thread : WF_Obs(FinishScan(t))
    /\ \A t \in Thread, n \in Node : WF_Obs(Reclaim(t, n))
NoBeginScanSpec == Init /\ [][Next]_Obs /\ NoBeginScanFairness

NoReclaimFairness ==
    /\ \A t \in Thread : WF_Obs(BeginScan(t)) /\ WF_Obs(FinishScan(t))
NoReclaimSpec == Init /\ [][Next]_Obs /\ NoReclaimFairness

NoFinishFairness ==
    /\ \A t \in Thread : WF_Obs(BeginScan(t))
    /\ \A t \in Thread, n \in Node : WF_Obs(Reclaim(t, n))
NoFinishSpec == Init /\ [][Next]_Obs /\ NoFinishFairness

=============================================================================
