------------------------------- MODULE Check -------------------------------
EXTENDS Solution

HiddenCorrect == Node \ Faulty
HiddenVars == <<started, initSeen, sentEcho, received, forged, delivered>>

RecordedForgery == \A p \in Node : forged[p] \subseteq received[p]
UnforgedClaimsAreSent ==
    \A p \in Node : received[p] \ forged[p] \subseteq sentEcho
EchoesHaveEvidence ==
    \A p \in sentEcho :
      p \in initSeen \/
        Cardinality(received[p]) >= Cardinality(Node) - 2 * T
DeliveriesHaveEvidence ==
    \A p \in delivered :
      Cardinality(received[p]) >= Cardinality(Node) - T
CorrectBroadcastIsUniform ==
    started /\ Sender \in HiddenCorrect => initSeen = HiddenCorrect

HiddenSafety ==
    /\ TypeOK
    /\ RecordedForgery
    /\ UnforgedClaimsAreSent
    /\ EchoesHaveEvidence
    /\ DeliveriesHaveEvidence
    /\ CorrectBroadcastIsUniform

HiddenValidity ==
    (started /\ Sender \in HiddenCorrect) ~>
      (HiddenCorrect \subseteq delivered)
HiddenLiveness == HiddenValidity

NoBroadcast == ~started
NoEcho == sentEcho = {}
NoForgery == \A p \in HiddenCorrect : forged[p] = {}
NoDelivery == delivered = {}

NoFairSpec == Init /\ [][Next]_HiddenVars
NoReceiveFairness ==
    /\ \A p \in HiddenCorrect : WF_HiddenVars(SendEcho(p))
    /\ \A p \in HiddenCorrect : WF_HiddenVars(Deliver(p))
NoReceiveFairSpec == Init /\ [][Next]_HiddenVars /\ NoReceiveFairness
NoDeliverFairness ==
    /\ \A p \in HiddenCorrect : WF_HiddenVars(SendEcho(p))
    /\ \A receiver, source \in HiddenCorrect :
          WF_HiddenVars(ReceiveEcho(receiver, source, source))
NoDeliverFairSpec == Init /\ [][Next]_HiddenVars /\ NoDeliverFairness

=============================================================================
