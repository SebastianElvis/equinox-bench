------------------------------ MODULE Check ------------------------------
EXTENDS Solution
HNode == 1..N
HIds == {Id[n] : n \in HNode}
HVars == <<msgs, pc, initiator, state>>
HiddenType ==
  /\ Id \in Seq(Nat) /\ Len(Id) = N
  /\ \A m,n \in HNode : m # n => Id[m] # Id[n]
  /\ msgs \in [HNode -> SUBSET HIds]
  /\ pc \in [HNode -> {"Start","Receive"}]
  /\ initiator \in [HNode -> BOOLEAN]
  /\ state \in [HNode -> {"cand","lost","won"}]
HiddenSafety ==
  /\ HiddenType
  /\ Cardinality({n \in HNode : state[n] = "won"}) <= 1
  /\ \A n \in HNode : state[n] = "won" =>
       /\ initiator[n]
       /\ \A m \in HNode \ {n} :
            /\ state[m] = "lost"
            /\ initiator[m] => Id[m] > Id[n]
HiddenLiveness ==
  (\E n \in HNode : state[n] = "cand") => <>(\E n \in HNode : state[n] = "won")
HiddenNodeStep(n) == Start(n) \/ \E id \in HIds : Handle(n,id)
RequiredFairness == \A n \in HNode : WF_HVars(HiddenNodeStep(n))
=============================================================================
