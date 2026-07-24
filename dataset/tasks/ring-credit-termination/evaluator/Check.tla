-------------------------------- MODULE Check --------------------------------
EXTENDS Solution

Obs == <<active, color, counter, pending, tokenPos, tokenSum, tokenColor>>

RECURSIVE HiddenCounterSum(_)
HiddenCounterSum(i) ==
    IF i < 0 THEN 0 ELSE counter[i] + HiddenCounterSum(i - 1)

RECURSIVE HiddenPendingSum(_)
HiddenPendingSum(i) ==
    IF i < 0 THEN 0 ELSE pending[i] + HiddenPendingSum(i - 1)

HiddenTerminated ==
    /\ \A i \in 0..(N - 1) : ~active[i]
    /\ HiddenPendingSum(N - 1) = 0

HiddenDetected ==
    /\ tokenPos = 0
    /\ tokenColor = "white"
    /\ tokenSum + counter[0] = 0
    /\ color[0] = "white"
    /\ ~active[0]

HiddenSafety ==
    /\ TypeOK
    /\ HiddenCounterSum(N - 1) = HiddenPendingSum(N - 1)
    /\ HiddenDetected => HiddenTerminated

HiddenLiveness == HiddenTerminated ~> HiddenDetected

HiddenSystem ==
    StartRound \/ \E i \in 1..(N - 1) : PassToken(i)

HiddenRequiredFairness == WF_Obs(HiddenSystem)

TokenAway == tokenPos # 0
TrafficExists == \E i \in 0..(N - 1) : pending[i] > 0
NegativeCreditExists == \E i \in 0..(N - 1) : counter[i] < 0

NoTokenAway == ~TokenAway
NoTraffic == ~TrafficExists
NoNegativeCredit == ~NegativeCreditExists
NoDetection == ~HiddenDetected

UnfairSpec == Init /\ [][Next]_Obs

OnlyStartFairSpec ==
    /\ Init
    /\ [][Next]_Obs
    /\ WF_Obs(StartRound)

OnlyPassFairness ==
    \A i \in 1..(N - 1) : WF_Obs(PassToken(i))

OnlyPassFairSpec ==
    /\ Init
    /\ [][Next]_Obs
    /\ OnlyPassFairness

=============================================================================
