-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, Naturals, FiniteSets

HiddenVars ==
    <<app, sentSeq, network, phase, localSnap, postRecord,
      cutKnown, cut, channelSnap, markers>>

HiddenTypeOK == TypeOK

HiddenPrefixDrained(p, q) ==
    \A m \in network :
        ~(m.src = q /\ m.dst = p /\ m.seq <= cut[p][q])

HiddenLinkWellFormed ==
    /\ \A p \in Proc : sentSeq[p][p] = 0
    /\ \A p \in Proc :
         /\ postRecord[p][p] = {}
         /\ channelSnap[p][p] = {}
         /\ ~cutKnown[p][p]
         /\ cut[p][p] = 0
    /\ \A p, q \in Proc :
         \A m \in postRecord[p][q] :
             /\ m.src = q
             /\ m.dst = p
             /\ m.seq <= sentSeq[q][p]
    /\ \A p, q \in Proc :
         channelSnap[p][q] \subseteq postRecord[p][q]

HiddenCompletedCut ==
    \A p \in Proc :
      phase[p] = "done" =>
        \A q \in Proc \ {p} :
          /\ cutKnown[p][q]
          /\ HiddenPrefixDrained(p, q)
          /\ channelSnap[p][q] =
               {m \in postRecord[p][q] : m.seq <= cut[p][q]}

HiddenSafety ==
    /\ HiddenTypeOK
    /\ HiddenLinkWellFormed
    /\ HiddenCompletedCut

ReachMessage == network # {}
ReachRecorded == \E p \in Proc : phase[p] = "recorded"
ReachCutBeforePrefix ==
    \E p, q \in Proc :
      /\ cutKnown[q][p]
      /\ \E m \in network :
           m.src = p /\ m.dst = q /\ m.seq <= cut[q][p]
ReachPrefixBeforeCut ==
    \E p, q \in Proc :
      /\ phase[q] # "idle"
      /\ ~cutKnown[q][p]
      /\ postRecord[q][p] # {}
ReachClassified ==
    \E p, q \in Proc : channelSnap[p][q] # {}
ReachAllDone == \A p \in Proc : phase[p] = "done"

NoMessage == ~ReachMessage
NoRecorded == ~ReachRecorded
NoCutBeforePrefix == ~ReachCutBeforePrefix
NoPrefixBeforeCut == ~ReachPrefixBeforeCut
NoClassified == ~ReachClassified
NotAllDone == ~ReachAllDone

HiddenDeliverySystem ==
    \E p, q \in Proc, s \in 1..MaxSend : Deliver(p, q, s)

HiddenMarkerSystem == \E p, q \in Proc : DeliverCut(p, q)
HiddenFinishSystem == \E p \in Proc : FinishSnapshot(p)

FairSpec ==
    /\ Init
    /\ [][Next]_HiddenVars
    /\ WF_HiddenVars(HiddenDeliverySystem)
    /\ WF_HiddenVars(HiddenMarkerSystem)
    /\ WF_HiddenVars(HiddenFinishSystem)

UnfairSpec == Init /\ [][Next]_HiddenVars

NoMarkerFairSpec ==
    /\ Init
    /\ [][Next]_HiddenVars
    /\ WF_HiddenVars(HiddenDeliverySystem)
    /\ WF_HiddenVars(HiddenFinishSystem)

NoFinishFairSpec ==
    /\ Init
    /\ [][Next]_HiddenVars
    /\ WF_HiddenVars(HiddenDeliverySystem)
    /\ WF_HiddenVars(HiddenMarkerSystem)

HiddenSnapshotStarted == \E p \in Proc : phase[p] # "idle"
HiddenAllDone == \A p \in Proc : phase[p] = "done"
HiddenLiveness == HiddenSnapshotStarted ~> HiddenAllDone

HiddenCandidateLiveness == HiddenLiveness

HiddenRequiredFairness ==
    /\ WF_HiddenVars(HiddenDeliverySystem)
    /\ WF_HiddenVars(HiddenMarkerSystem)
    /\ WF_HiddenVars(HiddenFinishSystem)

=============================================================================
