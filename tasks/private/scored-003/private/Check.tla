-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, Naturals, Integers, Sequences, FiniteSets, TLC

HiddenOrdinary == Node \ {HeadNode, TailNode}
HiddenCurrentNodes == {chain[i] : i \in 1..Len(chain)}

ReachBeginInsert == \E p \in Proc : phase[p] = "insertSearch"
ReachSearchInsert == \E p \in Proc : phase[p] = "insertLink"
ReachLinkInsert == \E p \in Proc : phase[p] = "waitStamp" /\ op[p] = "insert"
ReachBeginRemove == \E p \in Proc : phase[p] = "removeSearch"
ReachSearchRemove == \E p \in Proc : phase[p] = "removeMark"
ReachMarkRemove == \E p \in Proc : phase[p] = "trimPrepare" /\ checkpoint[p] = "postMark"
ReachPrepareTrim == \E p \in Proc : phase[p] = "trimCommit"
ReachCommitTrim == \E p \in Proc : phase[p] = "waitStamp" /\ op[p] = "remove"
ReachHelpTimestamp == \E n \in HiddenOrdinary : updateKind[n] # "none" /\ timestamp[n] # None
ReachBeginRange == \E p \in Proc : op[p] = "range" /\ queryTS[p] > 0
ReachReadNext == \E p \in Proc : phase[p] = "rangeValidateNext"
ReachValidateNext == \E p \in Proc :
  phase[p] \in {"rangeCollect", "rangePrior", "rangeFinish"} /\ op[p] = "range"
ReachFollowPrior == \E p \in Proc : phase[p] = "rangeValidatePrior"
ReachValidatePrior == \E p \in Proc :
  phase[p] = "rangeCollect" /\ savedTarget[p] \in HiddenOrdinary
ReachCollectRange == \E p \in Proc : rangeResult[p] # {}
ReachFinishRange == \E p \in Proc : op[p] = "none" /\ queryTS[p] > 0
ReachRetire == \E n \in HiddenOrdinary : lifecycle[n] = "retired"
ReachReallocate == \E n \in HiddenOrdinary : lifecycle[n] = "free" /\ birth[n] > 0
ReachRollback == \E p \in Proc :
  /\ op[p] = "range" /\ phase[p] = "rangeNext" /\ cursor[p] = HeadNode
  /\ savedTarget[p] \in Node
  /\ birth[savedTarget[p]] > savedSourceBirth[p]

AllRequiredActionsReachable ==
  /\ ReachBeginInsert /\ ReachSearchInsert /\ ReachLinkInsert
  /\ ReachBeginRemove /\ ReachSearchRemove /\ ReachMarkRemove
  /\ ReachPrepareTrim /\ ReachCommitTrim /\ ReachHelpTimestamp
  /\ ReachBeginRange /\ ReachReadNext /\ ReachValidateNext
  /\ ReachFollowPrior /\ ReachValidatePrior /\ ReachCollectRange
  /\ ReachFinishRange /\ ReachRetire /\ ReachReallocate /\ ReachRollback

NeverBeginInsert == ~ReachBeginInsert
NeverSearchInsert == ~ReachSearchInsert
NeverLinkInsert == ~ReachLinkInsert
NeverBeginRemove == ~ReachBeginRemove
NeverSearchRemove == ~ReachSearchRemove
NeverMarkRemove == ~ReachMarkRemove
NeverPrepareTrim == ~ReachPrepareTrim
NeverCommitTrim == ~ReachCommitTrim
NeverHelpTimestamp == ~ReachHelpTimestamp
NeverBeginRange == ~ReachBeginRange
NeverReadNext == ~ReachReadNext
NeverValidateNext == ~ReachValidateNext
NeverFollowPrior == ~ReachFollowPrior
NeverValidatePrior == ~ReachValidatePrior
NeverCollectRange == ~ReachCollectRange
NeverFinishRange == ~ReachFinishRange
NeverRetire == ~ReachRetire
NeverReallocate == ~ReachReallocate
NeverRollback == ~ReachRollback

HiddenBaseSafety ==
  /\ TypeOK
  /\ chain[1] = HeadNode /\ chain[Len(chain)] = TailNode
  /\ \A i \in 1..(Len(chain)-1) : next[chain[i]] = chain[i+1]
  /\ Cardinality(HiddenCurrentNodes) = Len(chain)
  /\ \A i \in 2..(Len(chain)-2) :
       nodeKey[chain[i]] = LowKey /\ nodeKey[chain[i+1]] = HighKey
  /\ \A n \in HiddenCurrentNodes \ {HeadNode,TailNode} :
       lifecycle[n] = "live"
  /\ \A n \in Node : nextVersion[n] >= birth[n]
  /\ completed <= started
  /\ abstractMap = mapHistory[globalTS]
  /\ \A p \in Proc :
       p \in validationFailed =>
         phase[p] \in {"rangeValidateNext","rangeValidatePrior"}
  /\ \A n \in HiddenOrdinary :
       updateKind[n] = "trim" /\ lifecycle[n] = "live" => prior[n] # None

HiddenSafety ==
  /\ HiddenBaseSafety
  /\ \A p \in Proc :
       op[p] = "none" /\ queryTS[p] > 0 =>
         rangeResult[p] = {k \in Key : mapHistory[queryTS[p]][k] # None}
  /\ \A n \in HiddenOrdinary :
       lifecycle[n] = "live" /\ timestamp[n] = None =>
         updateKind[n] \in {"insert", "trim"}
  /\ \A n \in HiddenOrdinary :
       lifecycle[n] = "prepared" =>
         /\ updateKind[n] = "trim"
         /\ timestamp[n] = None
         /\ prior[n] # None
  /\ \A n \in HiddenOrdinary :
       lifecycle[n] = "free" =>
         /\ nodeKey[n] = None /\ nodeValue[n] = None
         /\ next[n] = None /\ prior[n] = None /\ timestamp[n] = None
  /\ \A n \in HiddenOrdinary :
       lifecycle[n] \in {"unlinked", "retired", "free"} => n \notin HiddenCurrentNodes
  /\ \A p \in Proc :
       checkpoint[p] = "postMark" => victim[p] # None

SmallConstraint == StateConstraint
MediumConstraint == StateConstraint
EdgeConstraint == StateConstraint
CoreConstraint == StateConstraint /\ started <= 2

=============================================================================
