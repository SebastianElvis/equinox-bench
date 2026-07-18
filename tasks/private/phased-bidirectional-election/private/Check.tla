-------------------------------- MODULE Check -------------------------------
EXTENDS Solution

HiddenVars == <<status, phase, awaiting, messages>>
HiddenNode == 0..(N - 1)
HighestNode == N - 1

HiddenMessageOrigins ==
    \A m \in messages : m.origin \in HiddenNode

HiddenLeaderSoundness ==
    \A p \in HiddenNode : status[p] = "leader" => p = HighestNode

HiddenCleanup ==
    \A p \in HiddenNode :
      status[p] \in {"passive", "leader"} => awaiting[p] = {}

HiddenSafety ==
    /\ TypeOK
    /\ Safety
    /\ HiddenMessageOrigins
    /\ HiddenLeaderSoundness
    /\ HiddenCleanup

HiddenProgress == <> (status[HighestNode] = "leader")

NoMessage == messages = {}
NoPassive == \A p \in HiddenNode : status[p] # "passive"
NoReply == \A m \in messages : m.kind # "reply"
NoAdvanced == \A p \in HiddenNode : phase[p] = 0
NoLeader == \A p \in HiddenNode : status[p] # "leader"

NoFairSpec == Init /\ [][Next]_HiddenVars

NoLaunchFairness ==
    \A p \in HiddenNode :
      /\ WF_HiddenVars(SuppressProbe(p))
      /\ WF_HiddenVars(ForwardProbe(p))
      /\ WF_HiddenVars(TurnProbe(p))
      /\ WF_HiddenVars(ReturnProbe(p))
      /\ WF_HiddenVars(ForwardReply(p))
      /\ WF_HiddenVars(AcceptReply(p))
      /\ WF_HiddenVars(DiscardReply(p))

NoLaunchFairSpec == Init /\ [][Next]_HiddenVars /\ NoLaunchFairness

NoTurnFairness ==
    \A p \in HiddenNode :
      /\ WF_HiddenVars(Launch(p))
      /\ WF_HiddenVars(SuppressProbe(p))
      /\ WF_HiddenVars(ForwardProbe(p))
      /\ WF_HiddenVars(ReturnProbe(p))
      /\ WF_HiddenVars(ForwardReply(p))
      /\ WF_HiddenVars(AcceptReply(p))
      /\ WF_HiddenVars(DiscardReply(p))

NoTurnFairSpec == Init /\ [][Next]_HiddenVars /\ NoTurnFairness

=============================================================================
