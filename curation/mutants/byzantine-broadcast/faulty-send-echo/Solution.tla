------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Node, Faulty, Sender, T

Correct == Node \ Faulty
N == Cardinality(Node)

VARIABLES started, initSeen, sentEcho, received, delivered

vars == <<started, initSeen, sentEcho, received, delivered>>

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
    /\ delivered \subseteq Correct

Init ==
    /\ started = FALSE
    /\ initSeen = {}
    /\ sentEcho = {}
    /\ received = [p \in Node |-> {}]
    /\ delivered = {}

Broadcast(recipients) ==
    /\ ~started
    /\ recipients \subseteq Correct
    /\ IF Sender \in Correct
          THEN recipients = Correct
          ELSE TRUE
    /\ started' = TRUE
    /\ initSeen' = recipients
    /\ UNCHANGED <<sentEcho, received, delivered>>

SendEcho(p) ==
    /\ p \in Node
    /\ p \notin sentEcho
    /\ \/ p \in Faulty
       \/ p \in initSeen
       \/ Cardinality(received[p]) >= N - 2 * T
    /\ sentEcho' = sentEcho \cup {p}
    /\ UNCHANGED <<started, initSeen, received, delivered>>

ReceiveEcho(receiver, sender) ==
    /\ receiver \in Correct
    /\ sender \in Node
    /\ sender \notin received[receiver]
    /\ sender \in sentEcho \/ sender \in Faulty
    /\ received' =
         [received EXCEPT ![receiver] = @ \cup {sender}]
    /\ UNCHANGED <<started, initSeen, sentEcho, delivered>>

Deliver(p) ==
    /\ p \in Correct
    /\ p \notin delivered
    /\ Cardinality(received[p]) >= N - T
    /\ delivered' = delivered \cup {p}
    /\ UNCHANGED <<started, initSeen, sentEcho, received>>

Next ==
    \/ \E recipients \in SUBSET Node : Broadcast(recipients)
    \/ \E p \in Node : SendEcho(p)
    \/ \E receiver, sender \in Node : ReceiveEcho(receiver, sender)
    \/ \E p \in Node : Deliver(p)

Fairness ==
    /\ \A p \in Correct : WF_vars(SendEcho(p))
    /\ \A receiver, sender \in Correct :
          WF_vars(ReceiveEcho(receiver, sender))
    /\ \A p \in Correct : WF_vars(Deliver(p))

Spec == Init /\ [][Next]_vars /\ Fairness

Safety ==
    /\ initSeen \subseteq Correct
    /\ sentEcho \subseteq Correct
    /\ delivered \subseteq Correct

Validity ==
    (started /\ Sender \in Correct) ~> (Correct \subseteq delivered)

Relay ==
    \A p \in Correct :
      (p \in delivered) ~> (Correct \subseteq delivered)

Liveness == Validity /\ Relay

StateConstraint == TRUE

=============================================================================
