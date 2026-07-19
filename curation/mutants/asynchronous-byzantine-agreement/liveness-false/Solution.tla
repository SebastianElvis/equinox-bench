------------------------- MODULE Solution -------------------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANTS Node, Faulty, Sender, T, MaxEchoReceipts, MaxReadyReceipts

Correct == Node \ Faulty
GuardEcho == (Cardinality(Node) + T + 2) \div 2
GuardReady == T + 1
GuardDecide == 2 * T + 1

VARIABLES started, initSeen, sentEcho, sentReady,
          receivedEcho, receivedReady, decided

vars == <<started, initSeen, sentEcho, sentReady,
          receivedEcho, receivedReady, decided>>

Init ==
  /\ started = FALSE
  /\ initSeen = {}
  /\ sentEcho = {}
  /\ sentReady = {}
  /\ receivedEcho = [p \in Correct |-> {}]
  /\ receivedReady = [p \in Correct |-> {}]
  /\ decided = {}

Broadcast(recipients) ==
  /\ ~started
  /\ recipients \subseteq Correct
  /\ Sender \in Correct => recipients = Correct
  /\ started' = TRUE
  /\ initSeen' = recipients
  /\ UNCHANGED <<sentEcho, sentReady, receivedEcho, receivedReady, decided>>

SendEcho(p) ==
  /\ p \in Correct
  /\ p \notin sentEcho
  /\ \/ p \in initSeen
     \/ Cardinality(receivedEcho[p]) >= GuardEcho
     \/ Cardinality(receivedReady[p]) >= GuardReady
  /\ sentEcho' = sentEcho \cup {p}
  /\ UNCHANGED <<started, initSeen, sentReady, receivedEcho,
                 receivedReady, decided>>

ReceiveEcho(receiver, sender) ==
  /\ receiver \in Correct
  /\ sender \in Node
  /\ sender \notin receivedEcho[receiver]
  /\ sender \in sentEcho \/ sender \in Faulty
  /\ receivedEcho' =
       [receivedEcho EXCEPT ![receiver] = @ \cup {sender}]
  /\ UNCHANGED <<started, initSeen, sentEcho, sentReady,
                 receivedReady, decided>>

SendReady(p) ==
  /\ p \in Correct
  /\ p \in sentEcho
  /\ p \notin sentReady
  /\ \/ Cardinality(receivedEcho[p]) >= GuardEcho
     \/ Cardinality(receivedReady[p]) >= GuardReady
  /\ sentReady' = sentReady \cup {p}
  /\ UNCHANGED <<started, initSeen, sentEcho, receivedEcho,
                 receivedReady, decided>>

ReceiveReady(receiver, sender) ==
  /\ receiver \in Correct
  /\ sender \in Node
  /\ sender \notin receivedReady[receiver]
  /\ sender \in sentReady \/ sender \in Faulty
  /\ receivedReady' =
       [receivedReady EXCEPT ![receiver] = @ \cup {sender}]
  /\ UNCHANGED <<started, initSeen, sentEcho, sentReady,
                 receivedEcho, decided>>

Decide(p) ==
  /\ p \in Correct
  /\ p \in sentReady
  /\ p \notin decided
  /\ Cardinality(receivedReady[p]) >= GuardDecide
  /\ decided' = decided \cup {p}
  /\ UNCHANGED <<started, initSeen, sentEcho, sentReady,
                 receivedEcho, receivedReady>>

Next ==
  \/ \E recipients \in SUBSET Correct : Broadcast(recipients)
  \/ \E p \in Correct : SendEcho(p)
  \/ \E receiver \in Correct, sender \in Node :
       ReceiveEcho(receiver, sender)
  \/ \E p \in Correct : SendReady(p)
  \/ \E receiver \in Correct, sender \in Node :
       ReceiveReady(receiver, sender)
  \/ \E p \in Correct : Decide(p)

Fairness ==
  /\ \A p \in Correct : WF_vars(SendEcho(p))
  /\ \A p \in Correct : WF_vars(SendReady(p))
  /\ \A p \in Correct : WF_vars(Decide(p))
  /\ \A receiver \in Correct, sender \in Correct :
       WF_vars(ReceiveEcho(receiver, sender))
  /\ \A receiver \in Correct, sender \in Correct :
       WF_vars(ReceiveReady(receiver, sender))

Spec == Init /\ [][Next]_vars /\ Fairness

TypeOK ==
  /\ started \in BOOLEAN
  /\ initSeen \subseteq Correct
  /\ sentEcho \subseteq Correct
  /\ sentReady \subseteq Correct
  /\ receivedEcho \in [Correct -> SUBSET Node]
  /\ receivedReady \in [Correct -> SUBSET Node]
  /\ decided \subseteq Correct

AuthenticatedReceipts ==
  /\ \A p \in Correct : receivedEcho[p] \subseteq sentEcho \cup Faulty
  /\ \A p \in Correct : receivedReady[p] \subseteq sentReady \cup Faulty

EchoEvidence ==
  \A p \in sentEcho :
    \/ p \in initSeen
    \/ Cardinality(receivedEcho[p]) >= GuardEcho
    \/ Cardinality(receivedReady[p]) >= GuardReady

ReadyEvidence ==
  \A p \in sentReady :
    /\ p \in sentEcho
    /\ \/ Cardinality(receivedEcho[p]) >= GuardEcho
       \/ Cardinality(receivedReady[p]) >= GuardReady

DecisionEvidence ==
  \A p \in decided :
    /\ p \in sentReady
    /\ Cardinality(receivedReady[p]) >= GuardDecide

CorrectBroadcastUniform ==
  Sender \in Correct /\ started => initSeen = Correct

Unforgeability == initSeen = {} => decided = {}

Safety ==
  /\ TypeOK
  /\ AuthenticatedReceipts
  /\ EchoEvidence
  /\ ReadyEvidence
  /\ DecisionEvidence
  /\ CorrectBroadcastUniform
  /\ Unforgeability

CorrectSenderValidity ==
  (started /\ Sender \in Correct) ~> (Correct \subseteq decided)

Relay ==
  \A p \in Correct : (p \in decided) ~> (Correct \subseteq decided)

LivenessBody == CorrectSenderValidity /\ Relay

Liveness == FALSE

StateConstraint ==
  /\ Cardinality(
       {<<p, q>> \in Correct \X Node : q \in receivedEcho[p]})
       <= MaxEchoReceipts
  /\ Cardinality(
       {<<p, q>> \in Correct \X Node : q \in receivedReady[p]})
       <= MaxReadyReceipts

=============================================================================
