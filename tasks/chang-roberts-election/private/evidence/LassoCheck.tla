--------------------------- MODULE LassoCheck ---------------------------
EXTENDS Solution
NoFairSpec == Init /\ [][Next]_vars
NoInitiatorInit == Init /\ initiator = [n \in Node |-> FALSE]
NoInitiatorSpec ==
  /\ NoInitiatorInit
  /\ [][Next]_vars
  /\ \A n \in Node : WF_vars(NodeStep(n))
=============================================================================
