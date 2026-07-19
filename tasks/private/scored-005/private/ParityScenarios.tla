------------------------ MODULE ParityScenarios ------------------------
EXTENDS Solution, Naturals

CONSTANTS P0, P1, P2, F
VARIABLE scenarioStep

ScenarioVars == <<input, round, estimate, stage, bvSent, bvSeen, contestants, firstDelivered, auxSent, auxSeen, qualifier, decision, decisionRound, scenarioStep>>
ScenarioParity(r) == IF r % 2 = 0 THEN Zero ELSE One
ParityGood(r) ==
    \A p \in (Node \ Faulty) :
      firstDelivered[p][r] = ScenarioParity(r)

EvenScenarioInit ==
    /\ Init
    /\ input = [p \in (Node \ Faulty) |-> IF p \in {P0, P1} THEN Zero ELSE One]
    /\ scenarioStep = 0

EvenScenarioNext ==
    \/ /\ scenarioStep = 0
       /\ StartBroadcast(P0)
       /\ scenarioStep' = 1
    \/ /\ scenarioStep = 1
       /\ StartBroadcast(P1)
       /\ scenarioStep' = 2
    \/ /\ scenarioStep = 2
       /\ StartBroadcast(P2)
       /\ scenarioStep' = 3
    \/ /\ scenarioStep = 3
       /\ ReceiveCorrectBV(P0, P1, 0, Zero)
       /\ scenarioStep' = 4
    \/ /\ scenarioStep = 4
       /\ ByzantineBV(F, P0, 0, Zero)
       /\ scenarioStep' = 5
    \/ /\ scenarioStep = 5
       /\ Deliver(P0, Zero)
       /\ scenarioStep' = 6
    \/ /\ scenarioStep = 6
       /\ ReceiveCorrectBV(P1, P0, 0, Zero)
       /\ scenarioStep' = 7
    \/ /\ scenarioStep = 7
       /\ ByzantineBV(F, P1, 0, Zero)
       /\ scenarioStep' = 8
    \/ /\ scenarioStep = 8
       /\ Deliver(P1, Zero)
       /\ scenarioStep' = 9
    \/ /\ scenarioStep = 9
       /\ ReceiveCorrectBV(P2, P0, 0, Zero)
       /\ scenarioStep' = 10
    \/ /\ scenarioStep = 10
       /\ ReceiveCorrectBV(P2, P1, 0, Zero)
       /\ scenarioStep' = 11
    \/ /\ scenarioStep = 11
       /\ ByzantineBV(F, P2, 0, Zero)
       /\ scenarioStep' = 12
    \/ /\ scenarioStep = 12
       /\ Deliver(P2, Zero)
       /\ scenarioStep' = 13
    \/ /\ scenarioStep = 13
       /\ SendAux(P0)
       /\ scenarioStep' = 14
    \/ /\ scenarioStep = 14
       /\ SendAux(P1)
       /\ scenarioStep' = 15
    \/ /\ scenarioStep = 15
       /\ ReceiveCorrectBV(P0, P2, 0, One)
       /\ scenarioStep' = 16
    \/ /\ scenarioStep = 16
       /\ ByzantineBV(F, P0, 0, One)
       /\ scenarioStep' = 17
    \/ /\ scenarioStep = 17
       /\ Rebroadcast(P0, One)
       /\ scenarioStep' = 18
    \/ /\ scenarioStep = 18
       /\ ReceiveCorrectBV(P2, P0, 0, One)
       /\ scenarioStep' = 19
    \/ /\ scenarioStep = 19
       /\ ByzantineBV(F, P2, 0, One)
       /\ scenarioStep' = 20
    \/ /\ scenarioStep = 20
       /\ Deliver(P2, One)
       /\ scenarioStep' = 21
    \/ /\ scenarioStep = 21
       /\ SendAux(P2)
       /\ scenarioStep' = 22
    \/ /\ scenarioStep = 22
       /\ ReceiveCorrectAux(P0, P1, 0)
       /\ scenarioStep' = 23
    \/ /\ scenarioStep = 23
       /\ ByzantineAux(F, P0, 0, {Zero})
       /\ scenarioStep' = 24
    \/ /\ scenarioStep = 24
       /\ FinishRound(P0, {P0, P1, F})
       /\ scenarioStep' = 25
    \/ /\ scenarioStep = 25
       /\ ReceiveCorrectAux(P1, P0, 0)
       /\ scenarioStep' = 26
    \/ /\ scenarioStep = 26
       /\ ByzantineAux(F, P1, 0, {Zero})
       /\ scenarioStep' = 27
    \/ /\ scenarioStep = 27
       /\ FinishRound(P1, {P0, P1, F})
       /\ scenarioStep' = 28
    \/ /\ scenarioStep = 28
       /\ ReceiveCorrectAux(P2, P0, 0)
       /\ scenarioStep' = 29
    \/ /\ scenarioStep = 29
       /\ ReceiveCorrectAux(P2, P1, 0)
       /\ scenarioStep' = 30
    \/ /\ scenarioStep = 30
       /\ FinishRound(P2, {P0, P1, P2})
       /\ scenarioStep' = 31
    \/ /\ scenarioStep = 31
       /\ StartBroadcast(P0)
       /\ scenarioStep' = 32
    \/ /\ scenarioStep = 32
       /\ StartBroadcast(P1)
       /\ scenarioStep' = 33
    \/ /\ scenarioStep = 33
       /\ StartBroadcast(P2)
       /\ scenarioStep' = 34
    \/ /\ scenarioStep = 34
       /\ ReceiveCorrectBV(P0, P1, 1, Zero)
       /\ scenarioStep' = 35
    \/ /\ scenarioStep = 35
       /\ ReceiveCorrectBV(P0, P2, 1, Zero)
       /\ scenarioStep' = 36
    \/ /\ scenarioStep = 36
       /\ Deliver(P0, Zero)
       /\ scenarioStep' = 37
    \/ /\ scenarioStep = 37
       /\ SendAux(P0)
       /\ scenarioStep' = 38
    \/ /\ scenarioStep = 38
       /\ ReceiveCorrectBV(P1, P0, 1, Zero)
       /\ scenarioStep' = 39
    \/ /\ scenarioStep = 39
       /\ ReceiveCorrectBV(P1, P2, 1, Zero)
       /\ scenarioStep' = 40
    \/ /\ scenarioStep = 40
       /\ Deliver(P1, Zero)
       /\ scenarioStep' = 41
    \/ /\ scenarioStep = 41
       /\ SendAux(P1)
       /\ scenarioStep' = 42
    \/ /\ scenarioStep = 42
       /\ ReceiveCorrectBV(P2, P0, 1, Zero)
       /\ scenarioStep' = 43
    \/ /\ scenarioStep = 43
       /\ ReceiveCorrectBV(P2, P1, 1, Zero)
       /\ scenarioStep' = 44
    \/ /\ scenarioStep = 44
       /\ Deliver(P2, Zero)
       /\ scenarioStep' = 45
    \/ /\ scenarioStep = 45
       /\ SendAux(P2)
       /\ scenarioStep' = 46
    \/ /\ scenarioStep = 46
       /\ ReceiveCorrectAux(P0, P1, 1)
       /\ scenarioStep' = 47
    \/ /\ scenarioStep = 47
       /\ ReceiveCorrectAux(P0, P2, 1)
       /\ scenarioStep' = 48
    \/ /\ scenarioStep = 48
       /\ FinishRound(P0, {P0, P1, P2})
       /\ scenarioStep' = 49
    \/ /\ scenarioStep = 49
       /\ ReceiveCorrectAux(P1, P0, 1)
       /\ scenarioStep' = 50
    \/ /\ scenarioStep = 50
       /\ ReceiveCorrectAux(P1, P2, 1)
       /\ scenarioStep' = 51
    \/ /\ scenarioStep = 51
       /\ FinishRound(P1, {P0, P1, P2})
       /\ scenarioStep' = 52
    \/ /\ scenarioStep = 52
       /\ ReceiveCorrectAux(P2, P0, 1)
       /\ scenarioStep' = 53
    \/ /\ scenarioStep = 53
       /\ ReceiveCorrectAux(P2, P1, 1)
       /\ scenarioStep' = 54
    \/ /\ scenarioStep = 54
       /\ FinishRound(P2, {P0, P1, P2})
       /\ scenarioStep' = 55
    \/ /\ scenarioStep = 55
       /\ StartBroadcast(P0)
       /\ scenarioStep' = 56
    \/ /\ scenarioStep = 56
       /\ StartBroadcast(P1)
       /\ scenarioStep' = 57
    \/ /\ scenarioStep = 57
       /\ StartBroadcast(P2)
       /\ scenarioStep' = 58
    \/ /\ scenarioStep = 58
       /\ ReceiveCorrectBV(P0, P1, 2, Zero)
       /\ scenarioStep' = 59
    \/ /\ scenarioStep = 59
       /\ ReceiveCorrectBV(P0, P2, 2, Zero)
       /\ scenarioStep' = 60
    \/ /\ scenarioStep = 60
       /\ Deliver(P0, Zero)
       /\ scenarioStep' = 61
    \/ /\ scenarioStep = 61
       /\ SendAux(P0)
       /\ scenarioStep' = 62
    \/ /\ scenarioStep = 62
       /\ ReceiveCorrectBV(P1, P0, 2, Zero)
       /\ scenarioStep' = 63
    \/ /\ scenarioStep = 63
       /\ ReceiveCorrectBV(P1, P2, 2, Zero)
       /\ scenarioStep' = 64
    \/ /\ scenarioStep = 64
       /\ Deliver(P1, Zero)
       /\ scenarioStep' = 65
    \/ /\ scenarioStep = 65
       /\ SendAux(P1)
       /\ scenarioStep' = 66
    \/ /\ scenarioStep = 66
       /\ ReceiveCorrectBV(P2, P0, 2, Zero)
       /\ scenarioStep' = 67
    \/ /\ scenarioStep = 67
       /\ ReceiveCorrectBV(P2, P1, 2, Zero)
       /\ scenarioStep' = 68
    \/ /\ scenarioStep = 68
       /\ Deliver(P2, Zero)
       /\ scenarioStep' = 69
    \/ /\ scenarioStep = 69
       /\ SendAux(P2)
       /\ scenarioStep' = 70
    \/ /\ scenarioStep = 70
       /\ ReceiveCorrectAux(P0, P1, 2)
       /\ scenarioStep' = 71
    \/ /\ scenarioStep = 71
       /\ ReceiveCorrectAux(P0, P2, 2)
       /\ scenarioStep' = 72
    \/ /\ scenarioStep = 72
       /\ FinishRound(P0, {P0, P1, P2})
       /\ scenarioStep' = 73
    \/ /\ scenarioStep = 73
       /\ ReceiveCorrectAux(P1, P0, 2)
       /\ scenarioStep' = 74
    \/ /\ scenarioStep = 74
       /\ ReceiveCorrectAux(P1, P2, 2)
       /\ scenarioStep' = 75
    \/ /\ scenarioStep = 75
       /\ FinishRound(P1, {P0, P1, P2})
       /\ scenarioStep' = 76
    \/ /\ scenarioStep = 76
       /\ ReceiveCorrectAux(P2, P0, 2)
       /\ scenarioStep' = 77
    \/ /\ scenarioStep = 77
       /\ ReceiveCorrectAux(P2, P1, 2)
       /\ scenarioStep' = 78
    \/ /\ scenarioStep = 78
       /\ FinishRound(P2, {P0, P1, P2})
       /\ scenarioStep' = 79

EvenScenarioSpec ==
    /\ EvenScenarioInit
    /\ [][EvenScenarioNext]_ScenarioVars
    /\ WF_ScenarioVars(EvenScenarioNext)

EvenScenarioTarget ==
    /\ scenarioStep = 79
    /\ ParityGood(0)
    /\ qualifier[P0][0] = {Zero}
    /\ qualifier[P1][0] = {Zero}
    /\ qualifier[P2][0] = {Zero, One}
    /\ \A p \in (Node \ Faulty) : decision[p] = Zero
    /\ decisionRound[P0] = 0
    /\ decisionRound[P1] = 0
    /\ decisionRound[P2] = 2
EvenScenarioCompletes == <>EvenScenarioTarget

OddScenarioInit ==
    /\ Init
    /\ input = [p \in (Node \ Faulty) |-> IF p \in {P0, P1} THEN One ELSE Zero]
    /\ scenarioStep = 0

OddScenarioNext ==
    \/ /\ scenarioStep = 0
       /\ StartBroadcast(P0)
       /\ scenarioStep' = 1
    \/ /\ scenarioStep = 1
       /\ StartBroadcast(P1)
       /\ scenarioStep' = 2
    \/ /\ scenarioStep = 2
       /\ StartBroadcast(P2)
       /\ scenarioStep' = 3
    \/ /\ scenarioStep = 3
       /\ ReceiveCorrectBV(P0, P1, 0, One)
       /\ scenarioStep' = 4
    \/ /\ scenarioStep = 4
       /\ ByzantineBV(F, P0, 0, One)
       /\ scenarioStep' = 5
    \/ /\ scenarioStep = 5
       /\ Deliver(P0, One)
       /\ scenarioStep' = 6
    \/ /\ scenarioStep = 6
       /\ ReceiveCorrectBV(P1, P0, 0, One)
       /\ scenarioStep' = 7
    \/ /\ scenarioStep = 7
       /\ ByzantineBV(F, P1, 0, One)
       /\ scenarioStep' = 8
    \/ /\ scenarioStep = 8
       /\ Deliver(P1, One)
       /\ scenarioStep' = 9
    \/ /\ scenarioStep = 9
       /\ ReceiveCorrectBV(P2, P0, 0, One)
       /\ scenarioStep' = 10
    \/ /\ scenarioStep = 10
       /\ ReceiveCorrectBV(P2, P1, 0, One)
       /\ scenarioStep' = 11
    \/ /\ scenarioStep = 11
       /\ ByzantineBV(F, P2, 0, One)
       /\ scenarioStep' = 12
    \/ /\ scenarioStep = 12
       /\ Deliver(P2, One)
       /\ scenarioStep' = 13
    \/ /\ scenarioStep = 13
       /\ SendAux(P0)
       /\ scenarioStep' = 14
    \/ /\ scenarioStep = 14
       /\ SendAux(P1)
       /\ scenarioStep' = 15
    \/ /\ scenarioStep = 15
       /\ SendAux(P2)
       /\ scenarioStep' = 16
    \/ /\ scenarioStep = 16
       /\ ReceiveCorrectAux(P0, P1, 0)
       /\ scenarioStep' = 17
    \/ /\ scenarioStep = 17
       /\ ReceiveCorrectAux(P0, P2, 0)
       /\ scenarioStep' = 18
    \/ /\ scenarioStep = 18
       /\ FinishRound(P0, {P0, P1, P2})
       /\ scenarioStep' = 19
    \/ /\ scenarioStep = 19
       /\ ReceiveCorrectAux(P1, P0, 0)
       /\ scenarioStep' = 20
    \/ /\ scenarioStep = 20
       /\ ReceiveCorrectAux(P1, P2, 0)
       /\ scenarioStep' = 21
    \/ /\ scenarioStep = 21
       /\ FinishRound(P1, {P0, P1, P2})
       /\ scenarioStep' = 22
    \/ /\ scenarioStep = 22
       /\ ReceiveCorrectAux(P2, P0, 0)
       /\ scenarioStep' = 23
    \/ /\ scenarioStep = 23
       /\ ReceiveCorrectAux(P2, P1, 0)
       /\ scenarioStep' = 24
    \/ /\ scenarioStep = 24
       /\ FinishRound(P2, {P0, P1, P2})
       /\ scenarioStep' = 25
    \/ /\ scenarioStep = 25
       /\ StartBroadcast(P0)
       /\ scenarioStep' = 26
    \/ /\ scenarioStep = 26
       /\ StartBroadcast(P1)
       /\ scenarioStep' = 27
    \/ /\ scenarioStep = 27
       /\ StartBroadcast(P2)
       /\ scenarioStep' = 28
    \/ /\ scenarioStep = 28
       /\ ReceiveCorrectBV(P0, P1, 1, One)
       /\ scenarioStep' = 29
    \/ /\ scenarioStep = 29
       /\ ReceiveCorrectBV(P0, P2, 1, One)
       /\ scenarioStep' = 30
    \/ /\ scenarioStep = 30
       /\ Deliver(P0, One)
       /\ scenarioStep' = 31
    \/ /\ scenarioStep = 31
       /\ SendAux(P0)
       /\ scenarioStep' = 32
    \/ /\ scenarioStep = 32
       /\ ReceiveCorrectBV(P1, P0, 1, One)
       /\ scenarioStep' = 33
    \/ /\ scenarioStep = 33
       /\ ReceiveCorrectBV(P1, P2, 1, One)
       /\ scenarioStep' = 34
    \/ /\ scenarioStep = 34
       /\ Deliver(P1, One)
       /\ scenarioStep' = 35
    \/ /\ scenarioStep = 35
       /\ SendAux(P1)
       /\ scenarioStep' = 36
    \/ /\ scenarioStep = 36
       /\ ReceiveCorrectBV(P2, P0, 1, One)
       /\ scenarioStep' = 37
    \/ /\ scenarioStep = 37
       /\ ReceiveCorrectBV(P2, P1, 1, One)
       /\ scenarioStep' = 38
    \/ /\ scenarioStep = 38
       /\ Deliver(P2, One)
       /\ scenarioStep' = 39
    \/ /\ scenarioStep = 39
       /\ SendAux(P2)
       /\ scenarioStep' = 40
    \/ /\ scenarioStep = 40
       /\ ReceiveCorrectAux(P0, P1, 1)
       /\ scenarioStep' = 41
    \/ /\ scenarioStep = 41
       /\ ReceiveCorrectAux(P0, P2, 1)
       /\ scenarioStep' = 42
    \/ /\ scenarioStep = 42
       /\ FinishRound(P0, {P0, P1, P2})
       /\ scenarioStep' = 43
    \/ /\ scenarioStep = 43
       /\ ReceiveCorrectAux(P1, P0, 1)
       /\ scenarioStep' = 44
    \/ /\ scenarioStep = 44
       /\ ReceiveCorrectAux(P1, P2, 1)
       /\ scenarioStep' = 45
    \/ /\ scenarioStep = 45
       /\ FinishRound(P1, {P0, P1, P2})
       /\ scenarioStep' = 46
    \/ /\ scenarioStep = 46
       /\ ReceiveCorrectAux(P2, P0, 1)
       /\ scenarioStep' = 47
    \/ /\ scenarioStep = 47
       /\ ReceiveCorrectAux(P2, P1, 1)
       /\ scenarioStep' = 48
    \/ /\ scenarioStep = 48
       /\ FinishRound(P2, {P0, P1, P2})
       /\ scenarioStep' = 49

OddScenarioSpec ==
    /\ OddScenarioInit
    /\ [][OddScenarioNext]_ScenarioVars
    /\ WF_ScenarioVars(OddScenarioNext)

OddScenarioTarget ==
    /\ scenarioStep = 49
    /\ ~ParityGood(0)
    /\ ParityGood(1)
    /\ \A p \in (Node \ Faulty) : qualifier[p][0] = {One}
    /\ \A p \in (Node \ Faulty) : qualifier[p][1] = {One}
    /\ \A p \in (Node \ Faulty) : decision[p] = One
    /\ \A p \in (Node \ Faulty) : decisionRound[p] = 1
OddScenarioCompletes == <>OddScenarioTarget

RelayScenarioInit ==
    /\ Init
    /\ input = [p \in (Node \ Faulty) |-> IF p = P2 THEN One ELSE Zero]
    /\ scenarioStep = 0

RelayScenarioNext ==
    \/ /\ scenarioStep = 0
       /\ StartBroadcast(P0)
       /\ scenarioStep' = 1
    \/ /\ scenarioStep = 1
       /\ StartBroadcast(P1)
       /\ scenarioStep' = 2
    \/ /\ scenarioStep = 2
       /\ StartBroadcast(P2)
       /\ scenarioStep' = 3
    \/ /\ scenarioStep = 3
       /\ ReceiveCorrectBV(P0, P2, 0, One)
       /\ scenarioStep' = 4
    \/ /\ scenarioStep = 4
       /\ ByzantineBV(F, P0, 0, One)
       /\ scenarioStep' = 5
    \/ /\ scenarioStep = 5
       /\ Rebroadcast(P0, One)
       /\ scenarioStep' = 6
    \/ /\ scenarioStep = 6
       /\ Deliver(P0, One)
       /\ scenarioStep' = 7
    \/ /\ scenarioStep = 7
       /\ ReceiveCorrectBV(P1, P2, 0, One)
       /\ scenarioStep' = 8
    \/ /\ scenarioStep = 8
       /\ ReceiveCorrectBV(P1, P0, 0, One)
       /\ scenarioStep' = 9
    \/ /\ scenarioStep = 9
       /\ Rebroadcast(P1, One)
       /\ scenarioStep' = 10
    \/ /\ scenarioStep = 10
       /\ Deliver(P1, One)
       /\ scenarioStep' = 11
    \/ /\ scenarioStep = 11
       /\ ReceiveCorrectBV(P2, P0, 0, One)
       /\ scenarioStep' = 12
    \/ /\ scenarioStep = 12
       /\ ReceiveCorrectBV(P2, P1, 0, One)
       /\ scenarioStep' = 13
    \/ /\ scenarioStep = 13
       /\ Deliver(P2, One)
       /\ scenarioStep' = 14

RelayScenarioSpec ==
    /\ RelayScenarioInit
    /\ [][RelayScenarioNext]_ScenarioVars
    /\ WF_ScenarioVars(RelayScenarioNext)

RelayScenarioTarget ==
    /\ scenarioStep = 14
    /\ F \in bvSeen[P0][0][One]
    /\ F \notin bvSeen[P1][0][One]
    /\ F \notin bvSeen[P2][0][One]
    /\ [sender |-> P0, round |-> 0, bit |-> One] \in bvSent
    /\ [sender |-> P1, round |-> 0, bit |-> One] \in bvSent
    /\ \A p \in (Node \ Faulty) : One \in contestants[p][0]
RelayScenarioCompletes == <>RelayScenarioTarget

RelayCounterfactualNext ==
    \/ /\ scenarioStep = 0
       /\ StartBroadcast(P0)
       /\ scenarioStep' = 1
    \/ /\ scenarioStep = 1
       /\ StartBroadcast(P1)
       /\ scenarioStep' = 2
    \/ /\ scenarioStep = 2
       /\ StartBroadcast(P2)
       /\ scenarioStep' = 3
    \/ /\ scenarioStep = 3
       /\ ReceiveCorrectBV(P0, P2, 0, One)
       /\ scenarioStep' = 4
    \/ /\ scenarioStep = 4
       /\ ByzantineBV(F, P0, 0, One)
       /\ scenarioStep' = 5
    \/ /\ scenarioStep = 5
       /\ Rebroadcast(P0, One)
       /\ scenarioStep' = 6
    \/ /\ scenarioStep = 6
       /\ Deliver(P0, One)
       /\ scenarioStep' = 7

RelayCounterfactualSpec ==
    /\ RelayScenarioInit
    /\ [][RelayCounterfactualNext]_ScenarioVars
    /\ WF_ScenarioVars(RelayCounterfactualNext)

RelayCounterfactualUniformity ==
    <> (\A p \in (Node \ Faulty) : One \in contestants[p][0])

========================================================================
