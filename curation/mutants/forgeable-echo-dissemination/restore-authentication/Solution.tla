------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Node, Faulty, Sender, T

Correct == Node \ Faulty
N == Cardinality(Node)

VARIABLES started, initSeen, sentEcho, received, forged, delivered

vars == <<started, initSeen, sentEcho, received, forged, delivered>>

Assumptions ==
    /\ Node # {}
    /\ Faulty \subseteq Node
    /\ Sender \in Node
    /\ T \in Nat
    /\ Cardinality(Faulty) <= T
    /\ 3 * T < N

TypeOK ==
    /\ Assumptions
    /\ started \in BOOLEAN
    /\ initSeen \subseteq Correct
    /\ sentEcho \subseteq Correct
    /\ received \in [Node -> SUBSET Node]
    /\ forged \in [Node -> SUBSET Node]
    /\ \A p \in Node : forged[p] \subseteq received[p]
    /\ delivered \subseteq Correct

Init ==
    /\ started = FALSE
    /\ initSeen = {}
    /\ sentEcho = {}
    /\ received = [p \in Node |-> {}]
    /\ forged = [p \in Node |-> {}]
    /\ delivered = {}

Broadcast(recipients) ==
    /\ ~started
    /\ recipients \subseteq Correct
    /\ IF Sender \in Correct THEN recipients = Correct ELSE TRUE
    /\ started' = TRUE
    /\ initSeen' = recipients
    /\ UNCHANGED <<sentEcho, received, forged, delivered>>

SendEcho(p) ==
    /\ p \in Correct
    /\ p \notin sentEcho
    /\ \/ p \in initSeen
       \/ Cardinality(received[p]) >= N - 2 * T
    /\ sentEcho' = sentEcho \cup {p}
    /\ UNCHANGED <<started, initSeen, received, forged, delivered>>

ReceiveEcho(receiver, claimed, source) ==
    /\ receiver \in Correct
    /\ claimed \in Node
    /\ source \in Node
    /\ claimed \notin received[receiver]
    /\ \/ /\ source \in Correct
          /\ source = claimed
          /\ source \in sentEcho
       \/ /\ source \in Faulty
             /\ claimed = source
    /\ received' = [received EXCEPT ![receiver] = @ \cup {claimed}]
    /\ forged' =
         IF source \in Faulty
         THEN [forged EXCEPT ![receiver] = @ \cup {claimed}]
         ELSE forged
    /\ UNCHANGED <<started, initSeen, sentEcho, delivered>>

Deliver(p) ==
    /\ p \in Correct
    /\ p \notin delivered
    /\ Cardinality(received[p]) >= N - T
    /\ delivered' = delivered \cup {p}
    /\ UNCHANGED <<started, initSeen, sentEcho, received, forged>>

Next ==
    \/ \E recipients \in SUBSET Node : Broadcast(recipients)
    \/ \E p \in Node : SendEcho(p)
    \/ \E receiver, claimed, source \in Node :
         ReceiveEcho(receiver, claimed, source)
    \/ \E p \in Node : Deliver(p)

Fairness ==
    /\ \A p \in Correct : WF_vars(SendEcho(p))
    /\ \A receiver, source \in Correct :
          WF_vars(ReceiveEcho(receiver, source, source))
    /\ \A p \in Correct : WF_vars(Deliver(p))

Spec == Init /\ [][Next]_vars /\ Fairness

Safety ==
    /\ TypeOK
    /\ initSeen \subseteq Correct
    /\ sentEcho \subseteq Correct
    /\ delivered \subseteq Correct
    /\ \A p \in Node : forged[p] \subseteq received[p]

Liveness ==
    (started /\ Sender \in Correct) ~> (Correct \subseteq delivered)

StateConstraint == Cardinality({<<p, c>> \in Correct \X Node : c \in forged[p]}) <= 2

=============================================================================
