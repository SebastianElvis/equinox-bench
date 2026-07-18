------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Proc, Value, MaxSend

Phase == {"idle", "recorded", "done"}
Message == [src : Proc, dst : Proc, seq : 1..MaxSend, val : Value]
Marker == [src : Proc, dst : Proc, limit : 0..MaxSend]

VARIABLES app, sentSeq, network, phase, localSnap, postRecord,
          cutKnown, cut, channelSnap, markers

vars == <<app, sentSeq, network, phase, localSnap, postRecord,
          cutKnown, cut, channelSnap, markers>>

EmptyLinkSets == [p \in Proc |-> [q \in Proc |-> {}]]
ZeroLinks == [p \in Proc |-> [q \in Proc |-> 0]]
FalseLinks == [p \in Proc |-> [q \in Proc |-> FALSE]]

TypeOK ==
    /\ Proc # {}
    /\ Cardinality(Proc) >= 2
    /\ Value # {}
    /\ MaxSend \in Nat \ {0}
    /\ app \in [Proc -> Nat]
    /\ sentSeq \in [Proc -> [Proc -> 0..MaxSend]]
    /\ network \subseteq Message
    /\ \A m \in network : m.src # m.dst /\ m.seq <= sentSeq[m.src][m.dst]
    /\ phase \in [Proc -> Phase]
    /\ localSnap \in [Proc -> Nat]
    /\ postRecord \in [Proc -> [Proc -> SUBSET Message]]
    /\ cutKnown \in [Proc -> [Proc -> BOOLEAN]]
    /\ cut \in [Proc -> [Proc -> 0..MaxSend]]
    /\ channelSnap \in [Proc -> [Proc -> SUBSET Message]]
    /\ markers \subseteq Marker
    /\ \A p, q \in Proc :
         /\ \A m \in postRecord[p][q] : m.src = q /\ m.dst = p
         /\ \A m \in channelSnap[p][q] : m.src = q /\ m.dst = p
    /\ \A m \in markers : m.src # m.dst

Init ==
    /\ app = [p \in Proc |-> 0]
    /\ sentSeq = ZeroLinks
    /\ network = {}
    /\ phase = [p \in Proc |-> "idle"]
    /\ localSnap = [p \in Proc |-> 0]
    /\ postRecord = EmptyLinkSets
    /\ cutKnown = FalseLinks
    /\ cut = ZeroLinks
    /\ channelSnap = EmptyLinkSets
    /\ markers = {}

Send(p, q, v) ==
    /\ p \in Proc
    /\ q \in Proc \ {p}
    /\ v \in Value
    /\ sentSeq[p][q] < MaxSend
    /\ LET s == sentSeq[p][q] + 1
           m == [src |-> p, dst |-> q, seq |-> s, val |-> v]
       IN /\ sentSeq' = [sentSeq EXCEPT ![p][q] = s]
          /\ network' = network \cup {m}
    /\ UNCHANGED <<app, phase, localSnap, postRecord,
                   cutKnown, cut, channelSnap, markers>>

Deliver(p, q, s) ==
    /\ p \in Proc
    /\ q \in Proc \ {p}
    /\ s \in 1..MaxSend
    /\ \E m \in network : m.src = p /\ m.dst = q /\ m.seq = s
    /\ LET m == CHOOSE x \in network :
                    x.src = p /\ x.dst = q /\ x.seq = s
       IN /\ network' = network \ {m}
          /\ app' = [app EXCEPT ![q] = @ + 1]
          /\ postRecord' =
               IF phase[q] = "idle"
               THEN postRecord
               ELSE [postRecord EXCEPT ![q][p] = @ \cup {m}]
          /\ channelSnap' =
               IF phase[q] # "idle" /\ cutKnown[q][p] /\ s <= cut[q][p]
               THEN [channelSnap EXCEPT ![q][p] = @ \cup {m}]
               ELSE channelSnap
    /\ UNCHANGED <<sentSeq, phase, localSnap, cutKnown, cut, markers>>

OutgoingMarkers(p) ==
    {[src |-> p, dst |-> q, limit |-> sentSeq[p][q]] :
       q \in Proc \ {p}}

StartSnapshot(r) ==
    /\ r \in Proc
    /\ \A p \in Proc : phase[p] = "idle"
    /\ phase' = [phase EXCEPT ![r] = "recorded"]
    /\ localSnap' = [localSnap EXCEPT ![r] = app[r]]
    /\ markers' = markers \cup OutgoingMarkers(r)
    /\ UNCHANGED <<app, sentSeq, network, postRecord,
                   cutKnown, cut, channelSnap>>

DeliverCut(p, q) ==
    /\ p \in Proc
    /\ q \in Proc \ {p}
    /\ \E z \in markers : z.src = p /\ z.dst = q
    /\ \A m \in network : ~(m.src = p /\ m.dst = q)
    /\ LET z == CHOOSE x \in markers : x.src = p /\ x.dst = q
           newlyRecorded == phase[q] = "idle"
           prefix == {m \in postRecord[q][p] : m.seq <= z.limit}
       IN /\ markers' =
                (markers \ {z}) \cup
                IF newlyRecorded THEN OutgoingMarkers(q) ELSE {}
          /\ phase' =
                IF newlyRecorded
                THEN [phase EXCEPT ![q] = "recorded"]
                ELSE phase
          /\ localSnap' =
                IF newlyRecorded
                THEN [localSnap EXCEPT ![q] = app[q]]
                ELSE localSnap
          /\ cutKnown' = [cutKnown EXCEPT ![q][p] = TRUE]
          /\ cut' = [cut EXCEPT ![q][p] = z.limit]
          /\ channelSnap' = [channelSnap EXCEPT ![q][p] = prefix]
    /\ UNCHANGED <<app, sentSeq, network, postRecord>>

PrefixDrained(p, q) ==
    \A m \in network :
        ~(m.src = q /\ m.dst = p /\ m.seq <= cut[p][q])

FinishSnapshot(p) ==
    /\ p \in Proc
    /\ phase[p] = "recorded"
    /\ \A q \in Proc \ {p} : cutKnown[p][q] /\ PrefixDrained(p, q)
    /\ phase' = [phase EXCEPT ![p] = "done"]
    /\ UNCHANGED <<app, sentSeq, network, localSnap, postRecord,
                   cutKnown, cut, channelSnap, markers>>

DeliverySystem ==
    \E p, q \in Proc, s \in 1..MaxSend : Deliver(p, q, s)

MarkerSystem == \E p, q \in Proc : DeliverCut(p, q)
FinishSystem == \E p \in Proc : FinishSnapshot(p)

Next ==
    \/ \E p, q \in Proc, v \in Value : Send(p, q, v)
    \/ DeliverySystem
    \/ \E r \in Proc : StartSnapshot(r)
    \/ MarkerSystem
    \/ FinishSystem

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ WF_vars(DeliverySystem)
    /\ WF_vars(MarkerSystem)
    /\ WF_vars(FinishSystem)

ClassifiedExactly(p, q) ==
    channelSnap[p][q] =
      {m \in postRecord[p][q] : m.seq <= cut[p][q]}

Safety ==
    /\ \A p \in Proc :
         phase[p] # "idle" => localSnap[p] <= app[p]
    /\ \A p \in Proc :
         phase[p] = "done" =>
           \A q \in Proc \ {p} :
             /\ cutKnown[p][q]
             /\ ClassifiedExactly(p, q)

SnapshotStarted == \E p \in Proc : phase[p] # "idle"
AllDone == \A p \in Proc : phase[p] = "done"
Liveness == SnapshotStarted ~> AllDone

StateConstraint ==
    \A p \in Proc : app[p] <= (Cardinality(Proc) - 1) * MaxSend

=============================================================================

