-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, Naturals, FiniteSets, TLC

HiddenVars == <<store, active, phase, snapshot, readKeys, writeKeys,
                readValues, staged, missed, outcome>>

HiddenType ==
  /\ TypeOK
  /\ active = {t \in Tx : phase[t] \in {"reading", "updating", "checking"}}

HiddenSafety ==
  /\ Safety
  /\ \A t \in Tx :
       /\ missed[t] \in SUBSET Key
       /\ outcome[t] = "aborted" => t \notin active
       /\ outcome[t] = "committed" => t \notin active

Chosen == CHOOSE t \in Tx : TRUE
Other == CHOOSE t \in Tx \ {Chosen} : TRUE
K0 == CHOOSE k \in Key : TRUE
K1 == CHOOSE k \in Key \ {K0} : TRUE

ReachReading == \E t \in Tx : phase[t] = "reading"
ReachUpdating == \E t \in Tx : phase[t] = "updating"
ReachChecking == \E t \in Tx : phase[t] = "checking"
ReachCommit == \E t \in Tx : outcome[t] = "committed"
ReachAbort == \E t \in Tx : outcome[t] = "aborted"
ReachConflict ==
  \E t \in Tx : missed[t] \cap writeKeys[t] # {}
ReachOldSnapshot ==
  \E t \in active, k \in Key : snapshot[t][k] # store[k]
ReachDisjointCommits ==
  Cardinality({t \in Tx : outcome[t] = "committed"}) >= 2

NoReading == ~ReachReading
NoUpdating == ~ReachUpdating
NoChecking == ~ReachChecking
NoCommit == ~ReachCommit
NoAbort == ~ReachAbort
NoConflict == ~ReachConflict
NoOldSnapshot == ~ReachOldSnapshot
NoDisjointCommits == ~ReachDisjointCommits

StartChosen ==
  \E reads \in SUBSET Key, writes \in SUBSET Key :
    Start(Chosen, reads, writes)
AdvanceChosen ==
  ReadSnapshot(Chosen) \/ StageWrites(Chosen) \/
  Commit(Chosen) \/ Abort(Chosen)
ChosenStep == StartChosen \/ AdvanceChosen

PublicStep(t) ==
  \/ \E reads \in SUBSET Key, writes \in SUBSET Key : Start(t, reads, writes)
  \/ ReadSnapshot(t)
  \/ StageWrites(t)
  \/ Commit(t)
  \/ Abort(t)

FairChosenSpec ==
  /\ Init
  /\ [][ChosenStep]_HiddenVars
  /\ WF_HiddenVars(ChosenStep)

NoStartSpec ==
  /\ Init
  /\ [][ChosenStep]_HiddenVars
  /\ WF_HiddenVars(AdvanceChosen)

NoAdvanceSpec ==
  /\ Init
  /\ [][ChosenStep]_HiddenVars
  /\ WF_HiddenVars(StartChosen)

ChosenDone == <>(phase[Chosen] = "done")

RequiredFairness == \A t \in Tx : WF_HiddenVars(PublicStep(t))

=============================================================================
