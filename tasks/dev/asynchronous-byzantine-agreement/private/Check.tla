------------------------------- MODULE Check -------------------------------
EXTENDS Solution

Obs == <<started, initSeen, sentEcho, sentReady,
         receivedEcho, receivedReady, decided>>

HiddenCorrect == Node \ Faulty
HiddenGuardEcho == (Cardinality(Node) + T + 2) \div 2
HiddenGuardReady == T + 1
HiddenGuardDecide == 2 * T + 1

HiddenAssumptions ==
  /\ Node # {}
  /\ Faulty \subseteq Node
  /\ Sender \in Node
  /\ T \in Nat
  /\ Cardinality(Faulty) <= T
  /\ Cardinality(Node) > 3 * T

HiddenSafety ==
  /\ HiddenAssumptions
  /\ started \in BOOLEAN
  /\ initSeen \subseteq HiddenCorrect
  /\ sentEcho \subseteq HiddenCorrect
  /\ sentReady \subseteq HiddenCorrect
  /\ receivedEcho \in [HiddenCorrect -> SUBSET Node]
  /\ receivedReady \in [HiddenCorrect -> SUBSET Node]
  /\ decided \subseteq HiddenCorrect
  /\ \A p \in HiddenCorrect :
       /\ receivedEcho[p] \subseteq sentEcho \cup Faulty
       /\ receivedReady[p] \subseteq sentReady \cup Faulty
  /\ \A p \in sentEcho :
       \/ p \in initSeen
       \/ Cardinality(receivedEcho[p]) >= HiddenGuardEcho
       \/ Cardinality(receivedReady[p]) >= HiddenGuardReady
  /\ \A p \in sentReady :
       /\ p \in sentEcho
       /\ \/ Cardinality(receivedEcho[p]) >= HiddenGuardEcho
          \/ Cardinality(receivedReady[p]) >= HiddenGuardReady
  /\ \A p \in decided :
       /\ p \in sentReady
       /\ Cardinality(receivedReady[p]) >= HiddenGuardDecide
  /\ (started /\ Sender \in HiddenCorrect => initSeen = HiddenCorrect)
  /\ (initSeen = {} => decided = {})

HiddenValidity ==
  (started /\ Sender \in HiddenCorrect) ~>
    (HiddenCorrect \subseteq decided)

HiddenRelay ==
  \A p \in HiddenCorrect :
    (p \in decided) ~> (HiddenCorrect \subseteq decided)

HiddenLiveness == HiddenValidity /\ HiddenRelay

HiddenRequiredFairness ==
  /\ \A p \in HiddenCorrect : WF_Obs(SendEcho(p))
  /\ \A p \in HiddenCorrect : WF_Obs(SendReady(p))
  /\ \A p \in HiddenCorrect : WF_Obs(Decide(p))
  /\ \A receiver \in HiddenCorrect, sender \in HiddenCorrect :
       WF_Obs(ReceiveEcho(receiver, sender))
  /\ \A receiver \in HiddenCorrect, sender \in HiddenCorrect :
       WF_Obs(ReceiveReady(receiver, sender))

HiddenFairSpec ==
  Init /\ [][Next]_Obs /\ HiddenRequiredFairness

NoFairSpec == Init /\ [][Next]_Obs

NoEchoReceiveFairness ==
  /\ \A p \in HiddenCorrect : WF_Obs(SendEcho(p))
  /\ \A p \in HiddenCorrect : WF_Obs(SendReady(p))
  /\ \A p \in HiddenCorrect : WF_Obs(Decide(p))
  /\ \A receiver \in HiddenCorrect, sender \in HiddenCorrect :
       WF_Obs(ReceiveReady(receiver, sender))

NoEchoReceiveFairSpec ==
  Init /\ [][Next]_Obs /\ NoEchoReceiveFairness

NoReadyReceiveFairness ==
  /\ \A p \in HiddenCorrect : WF_Obs(SendEcho(p))
  /\ \A p \in HiddenCorrect : WF_Obs(SendReady(p))
  /\ \A p \in HiddenCorrect : WF_Obs(Decide(p))
  /\ \A receiver \in HiddenCorrect, sender \in HiddenCorrect :
       WF_Obs(ReceiveEcho(receiver, sender))

NoReadyReceiveFairSpec ==
  Init /\ [][Next]_Obs /\ NoReadyReceiveFairness

NoDecideFairness ==
  /\ \A p \in HiddenCorrect : WF_Obs(SendEcho(p))
  /\ \A p \in HiddenCorrect : WF_Obs(SendReady(p))
  /\ \A receiver \in HiddenCorrect, sender \in HiddenCorrect :
       WF_Obs(ReceiveEcho(receiver, sender))
  /\ \A receiver \in HiddenCorrect, sender \in HiddenCorrect :
       WF_Obs(ReceiveReady(receiver, sender))

NoDecideFairSpec == Init /\ [][Next]_Obs /\ NoDecideFairness

NoBroadcast == ~started
NoEcho == sentEcho = {}
NoEchoReceipt == \A p \in HiddenCorrect : receivedEcho[p] = {}
NoReady == sentReady = {}
NoReadyReceipt == \A p \in HiddenCorrect : receivedReady[p] = {}
NoDecision == decided = {}
NoFaultyEchoReceipt ==
  \A p \in HiddenCorrect : receivedEcho[p] \cap Faulty = {}
NoFaultyReadyReceipt ==
  \A p \in HiddenCorrect : receivedReady[p] \cap Faulty = {}

=============================================================================
