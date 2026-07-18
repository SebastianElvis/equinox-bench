-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, Naturals, Integers, Sequences, FiniteSets, TLC

HiddenVars == <<tokens, pending, pipe, estimate, used>>
HiddenStage == {"low", "high"}
HiddenZero == [s \in HiddenStage |-> 0]
HiddenAdd(a, b) == [s \in HiddenStage |-> a[s] + b[s]]

RECURSIVE HiddenSumSeq(_)
HiddenSumSeq(q) ==
  IF q = <<>> THEN HiddenZero
  ELSE HiddenAdd(Head(q), HiddenSumSeq(Tail(q)))

RECURSIVE HiddenSumNodeVec(_, _)
HiddenSumNodeVec(nodes, f) ==
  IF nodes = {} THEN HiddenZero
  ELSE
    LET n == CHOOSE x \in nodes : TRUE
    IN HiddenAdd(f[n], HiddenSumNodeVec(nodes \ {n}, f))

HiddenInitialVec ==
  [s \in HiddenStage |-> IF s = "low" THEN InitialLow ELSE 0]

HiddenIncoming(dst) ==
  HiddenSumNodeVec(Node,
    [src \in Node |->
      HiddenAdd(pending[src], HiddenSumSeq(pipe[src][dst]))])

HiddenType == TypeOK

HiddenAccounting ==
  \A dst \in Node :
    tokens = HiddenAdd(estimate[dst], HiddenIncoming(dst))

HiddenSafety ==
  /\ TypeOK
  /\ tokens["low"] + tokens["high"] = InitialLow
  /\ HiddenAccounting
  /\ \A dst \in Node : estimate[dst]["low"] = 0 => tokens["low"] = 0
  /\ \A n \in Node : pending[n]["high"] >= 0

Chosen == CHOOSE n \in Node : TRUE
Other == CHOOSE n \in Node \ {Chosen} : TRUE

ReachExecute == used # {}
ReachGain == \E src, dst \in Node : Len(pipe[src][dst]) > 0 /\ Head(pipe[src][dst])["high"] > 0
ReachLoss == \E src, dst \in Node : Len(pipe[src][dst]) > 0 /\ Head(pipe[src][dst])["low"] < 0
ReachDeliver == \E n \in Node : estimate[n] # HiddenInitialVec
ReachDelayed == \E n \in Node : estimate[n] # tokens
ReachTwoQueued == \E src, dst \in Node : Len(pipe[src][dst]) = 2
ReachDrained ==
  /\ (used = Node \/ tokens["low"] = 0)
  /\ \A n \in Node : pending[n] = HiddenZero
  /\ \A src, dst \in Node : pipe[src][dst] = <<>>

NoExecute == ~ReachExecute
NoGain == ~ReachGain
NoLoss == ~ReachLoss
NoDeliver == ~ReachDeliver
NoDelayed == ~ReachDelayed
NoTwoQueued == ~ReachTwoQueued
NoDrained == ~ReachDrained

PublicNodeStep(n) == Execute(n) \/ AnnounceGain(n) \/ AnnounceLoss(n)
PublicStep ==
  \/ \E n \in Node : PublicNodeStep(n)
  \/ \E src, dst \in Node : Deliver(src, dst)

RequiredFairness ==
  /\ \A n \in Node :
       /\ WF_HiddenVars(Execute(n))
       /\ WF_HiddenVars(AnnounceGain(n))
       /\ WF_HiddenVars(AnnounceLoss(n))
  /\ \A src, dst \in Node : WF_HiddenVars(Deliver(src, dst))

FullyFairSpec ==
  /\ Init
  /\ [][PublicStep]_HiddenVars
  /\ RequiredFairness

NoExecuteNext ==
  \/ \E n \in Node : AnnounceGain(n) \/ AnnounceLoss(n)
  \/ \E src, dst \in Node : Deliver(src, dst)

NoExecuteSpec ==
  /\ Init
  /\ [][NoExecuteNext]_HiddenVars
  /\ \A n \in Node : WF_HiddenVars(AnnounceGain(n)) /\ WF_HiddenVars(AnnounceLoss(n))
  /\ \A src, dst \in Node : WF_HiddenVars(Deliver(src, dst))

NoAnnounceNext ==
  \/ \E n \in Node : Execute(n)
  \/ \E src, dst \in Node : Deliver(src, dst)

NoAnnounceSpec ==
  /\ Init
  /\ [][NoAnnounceNext]_HiddenVars
  /\ \A n \in Node : WF_HiddenVars(Execute(n))
  /\ \A src, dst \in Node : WF_HiddenVars(Deliver(src, dst))

NoDeliverNext ==
  \E n \in Node : Execute(n) \/ AnnounceGain(n) \/ AnnounceLoss(n)

NoDeliverSpec ==
  /\ Init
  /\ [][NoDeliverNext]_HiddenVars
  /\ \A n \in Node :
       /\ WF_HiddenVars(Execute(n))
       /\ WF_HiddenVars(AnnounceGain(n))
       /\ WF_HiddenVars(AnnounceLoss(n))

=============================================================================
