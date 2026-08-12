---------------------------- MODULE Probe ----------------------------
EXTENDS Solution

NoDuplicateSchedule ==
  \A i, j \in DOMAIN V2 : i # j => V2[i] # V2[j]

ScheduledAreRequesters ==
  \A i \in DOMAIN V2 : V3[V2[i]] # {}

HoldersOfDifferentClientsDisjoint ==
  \A c \in Clients : V1[c] \cap V3[c] = {}

\* Reachability probes: each must FAIL (i.e. the situation is reachable).
NeverTwoScheduled == Len(V2) < 2
NeverPartialAlloc == \A c \in Clients : ~(V1[c] # {} /\ V3[c] # {})
NeverAllocOutOfOrder ==
  \A i \in DOMAIN V2 : \A j \in 1..i-1 : V1[V2[i]] = {}
=======================================================================
