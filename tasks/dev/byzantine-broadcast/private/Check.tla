------------------------------- MODULE Check -------------------------------
EXTENDS Solution

HiddenCorrect == Node \ Faulty
HiddenVars == <<started, initSeen, sentEcho, received, delivered>>

AuthenticatedReceipts ==
    \A p \in Node : received[p] \subseteq sentEcho \cup Faulty

EchoesHaveEvidence ==
    \A p \in sentEcho :
      p \in initSeen \/
        Cardinality(received[p]) >= Cardinality(Node) - 2 * T

DeliveriesHaveEvidence ==
    \A p \in delivered :
      Cardinality(received[p]) >= Cardinality(Node) - T

CorrectBroadcastIsUniform ==
    started /\ Sender \in HiddenCorrect => initSeen = HiddenCorrect

MonotoneSets ==
    /\ initSeen \subseteq initSeen'
    /\ sentEcho \subseteq sentEcho'
    /\ delivered \subseteq delivered'
    /\ \A p \in Node : received[p] \subseteq received'[p]

HiddenSafety ==
    /\ TypeOK
    /\ AuthenticatedReceipts
    /\ EchoesHaveEvidence
    /\ DeliveriesHaveEvidence
    /\ CorrectBroadcastIsUniform

HiddenValidity ==
    (started /\ Sender \in HiddenCorrect) ~>
      (HiddenCorrect \subseteq delivered)

HiddenRelay ==
    \A p \in HiddenCorrect :
      (p \in delivered) ~> (HiddenCorrect \subseteq delivered)

HiddenLiveness == HiddenValidity /\ HiddenRelay

NoBroadcast == ~started
NoEcho == sentEcho = {}
NoFaultyReceipt ==
    \A p \in HiddenCorrect : received[p] \cap Faulty = {}
NoDelivery == delivered = {}

NoFairSpec == Init /\ [][Next]_HiddenVars

NoReceiveFairness ==
    /\ \A p \in HiddenCorrect : WF_HiddenVars(SendEcho(p))
    /\ \A p \in HiddenCorrect : WF_HiddenVars(Deliver(p))

NoReceiveFairSpec == Init /\ [][Next]_HiddenVars /\ NoReceiveFairness

NoDeliverFairness ==
    /\ \A p \in HiddenCorrect : WF_HiddenVars(SendEcho(p))
    /\ \A receiver, sender \in HiddenCorrect :
          WF_HiddenVars(ReceiveEcho(receiver, sender))

NoDeliverFairSpec == Init /\ [][Next]_HiddenVars /\ NoDeliverFairness

=============================================================================
