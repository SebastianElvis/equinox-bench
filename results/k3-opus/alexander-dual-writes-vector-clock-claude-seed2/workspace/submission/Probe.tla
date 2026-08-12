---- MODULE Probe ----
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANT Hosts

ToJson(clock) ==
    LET dom   == DOMAIN clock
        n     == Cardinality(dom)
        order == CHOOSE f \in [1..n -> dom] :
                    \A i, j \in 1..n : i # j => f[i] # f[j]
        RECURSIVE Body(_)
        Body(i) == IF i > n
                   THEN ""
                   ELSE (IF i > 1 THEN "," ELSE "")
                          \o "\"" \o ToString(order[i]) \o "\":"
                          \o ToString(clock[order[i]])
                          \o Body(i + 1)
    IN "{" \o Body(1) \o "}"

VARIABLE x

Init == x = ToJson([h \in Hosts |-> 0])
Next == x' = x
Spec == Init /\ [][Next]_x
Show == PrintT(x) /\ TRUE
======================
