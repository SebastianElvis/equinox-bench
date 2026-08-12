---- MODULE Probe ----
EXTENDS Solution

(* Negated reachability probes: each of these should FAIL, i.e. the
   described situation must be reachable. *)
NoHit == \A k \in Key : O1(k).kind # "hit"
NoTornDurable == \A l \in LBA : V2[l] = NONE \/ V2[l].ok
NoDroppedRoot == ~(V5 # NONE /\ V2[V5] = NONE)
NoStaleRead == \A k \in Key : O1(k).kind = "hit" => V2[V5].txn = V4 - 1
NoA5 == ~(V5 # NONE /\ (\A m \in MetaSlots : ~ValidMeta(m)))
NoTwoTxn == V4 < 3
NoBothMetaValid == ~(\A m \in MetaSlots : ValidMeta(m))
NoDistinctMetaTxns == \A a, b \in MetaSlots :
    (ValidMeta(a) /\ ValidMeta(b)) => V2[a].txn = V2[b].txn
NoMultiKeyLeaf == \A l \in LBA :
    (V2[l] # NONE /\ V2[l].kind = "leaf")
      => (\E k \in Key : V2[l].entries[k] = NONE)
====
