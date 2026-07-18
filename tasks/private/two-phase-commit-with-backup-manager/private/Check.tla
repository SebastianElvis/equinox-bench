-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, Naturals, FiniteSets

Obs == <<workerState, managerState>>

HiddenTerminal == {"finalized", "cancelled", "unavailable"}

HiddenNoMixedOutcome ==
    ~(/\ \E w \in Worker : workerState[w] = "finalized"
      /\ \E w \in Worker : workerState[w] = "cancelled")

HiddenFailureBound ==
    Cardinality({w \in Worker : workerState[w] = "unavailable"}) <= 1

HiddenOpenDiscipline ==
    managerState = "open" =>
      ~\E w \in Worker : workerState[w] = "finalized"

HiddenSafety ==
    /\ TypeOK
    /\ HiddenNoMixedOutcome
    /\ HiddenFailureBound
    /\ HiddenOpenDiscipline

HiddenLiveness ==
    /\ <>(\A w \in Worker : workerState[w] \in HiddenTerminal)
    /\ <>(managerState \in {"finalize", "cancel"})

CertifiedExists == \E w \in Worker : workerState[w] = "certified"
CancelledExists == \E w \in Worker : workerState[w] = "cancelled"
UnavailableExists == \E w \in Worker : workerState[w] = "unavailable"
FinalizeVisible == managerState = "finalize"
CancelVisible == managerState = "cancel"
ObscuredExists == managerState = "obscured"
FinalizedExists == \E w \in Worker : workerState[w] = "finalized"
AllTerminal == \A w \in Worker : workerState[w] \in HiddenTerminal

NoCertified == ~CertifiedExists
NoCancelled == ~CancelledExists
NoUnavailable == ~UnavailableExists
NoFinalizeVisible == ~FinalizeVisible
NoCancelVisible == ~CancelVisible
NoObscured == ~ObscuredExists
NoFinalized == ~FinalizedExists
NotAllTerminal == ~AllTerminal

UnfairSpec == Init /\ [][Next]_Obs

NoApplyFairness ==
    /\ \A w \in Worker : WF_Obs(Certify(w) \/ LocalCancel(w))
    /\ WF_Obs(PrimaryFinalize \/ PrimaryCancel)
    /\ WF_Obs(Obscure)
    /\ WF_Obs(StandbyFinalize \/ StandbyCancel)
NoApplyFairSpec == Init /\ [][Next]_Obs /\ NoApplyFairness

NoStandbyFairness ==
    /\ \A w \in Worker :
         WF_Obs(Certify(w) \/ LocalCancel(w) \/ Stop(w) \/
                ApplyFinalize(w) \/ ApplyCancel(w))
    /\ WF_Obs(PrimaryFinalize \/ PrimaryCancel)
    /\ WF_Obs(Obscure)
NoStandbyFairSpec == Init /\ [][Next]_Obs /\ NoStandbyFairness

=============================================================================
