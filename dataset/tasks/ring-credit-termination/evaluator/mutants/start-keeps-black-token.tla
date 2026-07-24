------------------------------ MODULE Solution ------------------------------
EXTENDS Integers

CONSTANT N

Worker == 0..(N - 1)
Color == {"white", "black"}

VARIABLES active, color, counter, pending, tokenPos, tokenSum, tokenColor

vars == <<active, color, counter, pending, tokenPos, tokenSum, tokenColor>>

TypeOK ==
    /\ N \in Nat \ {0}
    /\ active \in [Worker -> BOOLEAN]
    /\ color \in [Worker -> Color]
    /\ counter \in [Worker -> Int]
    /\ pending \in [Worker -> Nat]
    /\ tokenPos \in Worker
    /\ tokenSum \in Int
    /\ tokenColor \in Color

Init ==
    /\ active \in [Worker -> BOOLEAN]
    /\ color \in [Worker -> Color]
    /\ counter = [i \in Worker |-> 0]
    /\ pending = [i \in Worker |-> 0]
    /\ tokenPos = 0
    /\ tokenSum = 0
    /\ tokenColor = "black"

StartRound ==
    /\ tokenPos = 0
    /\ (tokenColor = "black" \/ color[0] = "black" \/
        counter[0] + tokenSum > 0)
    /\ tokenPos' = N - 1
    /\ tokenSum' = 0
    /\ tokenColor' = "black"
    /\ color' = [color EXCEPT ![0] = "white"]
    /\ UNCHANGED <<active, counter, pending>>

PassToken(i) ==
    /\ i \in Worker \ {0}
    /\ tokenPos = i
    /\ ~active[i]
    /\ tokenPos' = i - 1
    /\ tokenSum' = tokenSum + counter[i]
    /\ tokenColor' =
         IF color[i] = "black" THEN "black" ELSE tokenColor
    /\ color' = [color EXCEPT ![i] = "white"]
    /\ UNCHANGED <<active, counter, pending>>

Send(i, j) ==
    /\ i \in Worker
    /\ j \in Worker \ {i}
    /\ active[i]
    /\ counter' = [counter EXCEPT ![i] = @ + 1]
    /\ pending' = [pending EXCEPT ![j] = @ + 1]
    /\ UNCHANGED <<active, color, tokenPos, tokenSum, tokenColor>>

Receive(i) ==
    /\ i \in Worker
    /\ pending[i] > 0
    /\ active' = [active EXCEPT ![i] = TRUE]
    /\ color' = [color EXCEPT ![i] = "black"]
    /\ counter' = [counter EXCEPT ![i] = @ - 1]
    /\ pending' = [pending EXCEPT ![i] = @ - 1]
    /\ UNCHANGED <<tokenPos, tokenSum, tokenColor>>

Deactivate(i) ==
    /\ i \in Worker
    /\ active[i]
    /\ active' = [active EXCEPT ![i] = FALSE]
    /\ UNCHANGED <<color, counter, pending, tokenPos, tokenSum, tokenColor>>

System == StartRound \/ \E i \in Worker \ {0} : PassToken(i)

Next ==
    \/ System
    \/ \E i, j \in Worker : Send(i, j)
    \/ \E i \in Worker : Receive(i) \/ Deactivate(i)

Spec == Init /\ [][Next]_vars /\ WF_vars(System)

RECURSIVE SumPending(_)
SumPending(i) == IF i < 0 THEN 0 ELSE pending[i] + SumPending(i - 1)

Terminated == (\A i \in Worker : ~active[i]) /\ SumPending(N - 1) = 0

Detected ==
    /\ tokenPos = 0
    /\ tokenColor = "white"
    /\ tokenSum + counter[0] = 0
    /\ color[0] = "white"
    /\ ~active[0]

Safety == Detected => Terminated
Liveness == Terminated ~> Detected

StateConstraint ==
    /\ \A i \in Worker : pending[i] <= 1 /\ counter[i] \in -1..1
    /\ tokenSum \in (-N)..N

=============================================================================
