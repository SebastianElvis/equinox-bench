---------------------------- MODULE Probe ----------------------------
EXTENDS Solution

(* Negated reachability probes: a violation means the scenario IS reachable. *)

NoLate == V8 = {}

NoLateAfterReconnect == ~(V8 # {} /\ V2 = "Established")

NoNewOccupantWithStaleLate ==
  ~(\E lc \in V8 : V11[lc.id] = "Issued" /\ lc.gen < V4[lc.id])

NoZcFullCycle == ~(\E i \in Ids : V11[i] = "Completed" /\ V7[i] = "Zc" /\ V3[i] = 2)

NoNonZcCompleted == ~(\E i \in Ids : V11[i] = "Completed" /\ V7[i] = "NonZc")

NoDownState == V2 # "Down"

NoTwoInflight == V5 < 2

NoBudgetExhausted == V6 < MaxOps
=============================================================================
