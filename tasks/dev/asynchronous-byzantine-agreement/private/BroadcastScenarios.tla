---------------------- MODULE BroadcastScenarios ----------------------
EXTENDS Solution

CONSTANTS P0, P1, P2, F
VARIABLE scenarioStep

ScenarioVars == <<started, initSeen, sentEcho, sentReady, receivedEcho, receivedReady, decided, scenarioStep>>

CorrectScenarioInit ==
    /\ Init
    /\ Sender = P0
    /\ Faulty = {F}
    /\ scenarioStep = 0

CorrectScenarioNext ==
    \/ /\ scenarioStep = 0
       /\ Broadcast({P0, P1, P2})
       /\ scenarioStep' = 1
    \/ /\ scenarioStep = 1
       /\ SendEcho(P0)
       /\ scenarioStep' = 2
    \/ /\ scenarioStep = 2
       /\ SendEcho(P1)
       /\ scenarioStep' = 3
    \/ /\ scenarioStep = 3
       /\ SendEcho(P2)
       /\ scenarioStep' = 4
    \/ /\ scenarioStep = 4
       /\ ReceiveEcho(P0, P0)
       /\ scenarioStep' = 5
    \/ /\ scenarioStep = 5
       /\ ReceiveEcho(P0, P1)
       /\ scenarioStep' = 6
    \/ /\ scenarioStep = 6
       /\ ReceiveEcho(P0, P2)
       /\ scenarioStep' = 7
    \/ /\ scenarioStep = 7
       /\ ReceiveEcho(P1, P0)
       /\ scenarioStep' = 8
    \/ /\ scenarioStep = 8
       /\ ReceiveEcho(P1, P1)
       /\ scenarioStep' = 9
    \/ /\ scenarioStep = 9
       /\ ReceiveEcho(P1, P2)
       /\ scenarioStep' = 10
    \/ /\ scenarioStep = 10
       /\ ReceiveEcho(P2, P0)
       /\ scenarioStep' = 11
    \/ /\ scenarioStep = 11
       /\ ReceiveEcho(P2, P1)
       /\ scenarioStep' = 12
    \/ /\ scenarioStep = 12
       /\ ReceiveEcho(P2, P2)
       /\ scenarioStep' = 13
    \/ /\ scenarioStep = 13
       /\ SendReady(P0)
       /\ scenarioStep' = 14
    \/ /\ scenarioStep = 14
       /\ SendReady(P1)
       /\ scenarioStep' = 15
    \/ /\ scenarioStep = 15
       /\ SendReady(P2)
       /\ scenarioStep' = 16
    \/ /\ scenarioStep = 16
       /\ ReceiveReady(P0, P0)
       /\ scenarioStep' = 17
    \/ /\ scenarioStep = 17
       /\ ReceiveReady(P0, P1)
       /\ scenarioStep' = 18
    \/ /\ scenarioStep = 18
       /\ ReceiveReady(P0, P2)
       /\ scenarioStep' = 19
    \/ /\ scenarioStep = 19
       /\ ReceiveReady(P1, P0)
       /\ scenarioStep' = 20
    \/ /\ scenarioStep = 20
       /\ ReceiveReady(P1, P1)
       /\ scenarioStep' = 21
    \/ /\ scenarioStep = 21
       /\ ReceiveReady(P1, P2)
       /\ scenarioStep' = 22
    \/ /\ scenarioStep = 22
       /\ ReceiveReady(P2, P0)
       /\ scenarioStep' = 23
    \/ /\ scenarioStep = 23
       /\ ReceiveReady(P2, P1)
       /\ scenarioStep' = 24
    \/ /\ scenarioStep = 24
       /\ ReceiveReady(P2, P2)
       /\ scenarioStep' = 25
    \/ /\ scenarioStep = 25
       /\ Decide(P0)
       /\ scenarioStep' = 26
    \/ /\ scenarioStep = 26
       /\ Decide(P1)
       /\ scenarioStep' = 27
    \/ /\ scenarioStep = 27
       /\ Decide(P2)
       /\ scenarioStep' = 28

CorrectScenarioSpec ==
    /\ CorrectScenarioInit
    /\ [][CorrectScenarioNext]_ScenarioVars
    /\ WF_ScenarioVars(CorrectScenarioNext)

CorrectScenarioTarget ==
    /\ scenarioStep = 28
    /\ initSeen = Node \ Faulty
    /\ decided = Node \ Faulty
CorrectScenarioCompletes == <>CorrectScenarioTarget

FaultyScenarioInit ==
    /\ Init
    /\ Sender = F
    /\ Faulty = {F}
    /\ scenarioStep = 0

FaultyScenarioNext ==
    \/ /\ scenarioStep = 0
       /\ Broadcast({P0, P1})
       /\ scenarioStep' = 1
    \/ /\ scenarioStep = 1
       /\ SendEcho(P0)
       /\ scenarioStep' = 2
    \/ /\ scenarioStep = 2
       /\ SendEcho(P1)
       /\ scenarioStep' = 3
    \/ /\ scenarioStep = 3
       /\ ReceiveEcho(P0, P0)
       /\ scenarioStep' = 4
    \/ /\ scenarioStep = 4
       /\ ReceiveEcho(P0, P1)
       /\ scenarioStep' = 5
    \/ /\ scenarioStep = 5
       /\ ReceiveEcho(P0, F)
       /\ scenarioStep' = 6
    \/ /\ scenarioStep = 6
       /\ SendReady(P0)
       /\ scenarioStep' = 7
    \/ /\ scenarioStep = 7
       /\ ReceiveReady(P1, P0)
       /\ scenarioStep' = 8
    \/ /\ scenarioStep = 8
       /\ ReceiveReady(P1, F)
       /\ scenarioStep' = 9
    \/ /\ scenarioStep = 9
       /\ SendReady(P1)
       /\ scenarioStep' = 10
    \/ /\ scenarioStep = 10
       /\ ReceiveReady(P0, P0)
       /\ scenarioStep' = 11
    \/ /\ scenarioStep = 11
       /\ ReceiveReady(P0, P1)
       /\ scenarioStep' = 12
    \/ /\ scenarioStep = 12
       /\ ReceiveReady(P0, F)
       /\ scenarioStep' = 13
    \/ /\ scenarioStep = 13
       /\ Decide(P0)
       /\ scenarioStep' = 14
    \/ /\ scenarioStep = 14
       /\ ReceiveReady(P2, P0)
       /\ scenarioStep' = 15
    \/ /\ scenarioStep = 15
       /\ ReceiveReady(P2, P1)
       /\ scenarioStep' = 16
    \/ /\ scenarioStep = 16
       /\ SendEcho(P2)
       /\ scenarioStep' = 17
    \/ /\ scenarioStep = 17
       /\ SendReady(P2)
       /\ scenarioStep' = 18
    \/ /\ scenarioStep = 18
       /\ ReceiveReady(P1, P1)
       /\ scenarioStep' = 19
    \/ /\ scenarioStep = 19
       /\ Decide(P1)
       /\ scenarioStep' = 20
    \/ /\ scenarioStep = 20
       /\ ReceiveReady(P2, P2)
       /\ scenarioStep' = 21
    \/ /\ scenarioStep = 21
       /\ Decide(P2)
       /\ scenarioStep' = 22

FaultyScenarioSpec ==
    /\ FaultyScenarioInit
    /\ [][FaultyScenarioNext]_ScenarioVars
    /\ WF_ScenarioVars(FaultyScenarioNext)

FaultyScenarioTarget ==
    /\ scenarioStep = 22
    /\ initSeen = {P0, P1}
    /\ P2 \notin initSeen
    /\ decided = Node \ Faulty
FaultyScenarioCompletes == <>FaultyScenarioTarget

========================================================================
