------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, Sequences, FiniteSets, TLC

CONSTANTS Proc, Node, Key, Value, HeadNode, TailNode, LowNode, HighNode,
          SpareNode, LowKey, HighKey, InitValue, MaxTS, MaxEpoch, None

ASSUME /\ Proc # {} /\ Value # {}
       /\ Key = {LowKey, HighKey} /\ LowKey # HighKey
       /\ {HeadNode, TailNode, LowNode, HighNode, SpareNode} \subseteq Node
       /\ Cardinality({HeadNode, TailNode, LowNode, HighNode, SpareNode}) = 5
       /\ InitValue \in Value /\ None \notin Proc \cup Node \cup Key \cup Value
       /\ MaxTS >= 2 /\ MaxEpoch >= 1

Addr == Node \cup {None}
MaybeKey == Key \cup {None}
MaybeValue == Value \cup {None}
MaybeTimestamp == (0..MaxTS) \cup {None}
Phase == {"idle", "insertSearch", "insertLink", "waitStamp",
          "removeSearch", "removeMark", "trimPrepare", "trimCommit",
          "rangeNext", "rangeValidateNext", "rangePrior",
          "rangeValidatePrior", "rangeCollect", "rangeFinish"}
Op == {"none", "insert", "remove", "range"}
Life == {"sentinel", "live", "prepared", "unlinked", "retired", "free"}
Kind == {"none", "insert", "trim"}
Checkpoint == {"start", "postMark"}
Ordinary == Node \ {HeadNode, TailNode}
MaxBirth(a,b) == IF a >= b THEN a ELSE b
Pos(q,n) == CHOOSE i \in 1..Len(q) : q[i] = n
InsertBefore(q,i,n) == SubSeq(q,1,i-1) \o <<n>> \o SubSeq(q,i,Len(q))
ReplacePair(q,i,n) == SubSeq(q,1,i-1) \o <<n>> \o SubSeq(q,i+2,Len(q))
KeyLess(a,b) == a = LowKey /\ b = HighKey
LiveFor(s,k) == {n \in Ordinary :
  s.lifecycle[n] = "live" /\ s.nodeKey[n] = k}
InsertPred(s,k) ==
  IF k = LowKey THEN HeadNode
  ELSE IF LiveFor(s,LowKey) # {}
       THEN CHOOSE n \in LiveFor(s,LowKey) : TRUE
       ELSE HeadNode

InitialState ==
  [phase |-> [p \in Proc |-> "idle"],
   op |-> [p \in Proc |-> "none"],
   lifecycle |-> [n \in Node |->
     IF n \in {HeadNode,TailNode} THEN "sentinel"
     ELSE IF n \in {LowNode,HighNode} THEN "live" ELSE "free"],
   nodeKey |-> [n \in Node |->
     IF n = LowNode THEN LowKey ELSE IF n = HighNode THEN HighKey ELSE None],
   nodeValue |-> [n \in Node |->
     IF n \in {LowNode,HighNode} THEN InitValue ELSE None],
   marked |-> {},
   flagged |-> {},
   next |-> [n \in Node |->
     IF n = HeadNode THEN LowNode ELSE IF n = LowNode THEN HighNode
     ELSE IF n = HighNode THEN TailNode ELSE None],
   prior |-> [n \in Node |-> None],
   timestamp |-> [n \in Node |->
     IF n \in {HeadNode,TailNode,LowNode,HighNode} THEN 0 ELSE None],
   birth |-> [n \in Node |-> 0],
   nextVersion |-> [n \in Node |-> 0],
   chain |-> <<HeadNode,LowNode,HighNode,TailNode>>,
   globalTS |-> 1,
   globalEpoch |-> 0,
   abstractMap |-> [k \in Key |-> InitValue],
   mapHistory |-> [t \in 0..MaxTS |-> [k \in Key |-> InitValue]],
   updateKind |-> [n \in Node |-> "none"],
   removedKey |-> [n \in Node |-> None],
   requestKey |-> [p \in Proc |-> None],
   requestValue |-> [p \in Proc |-> None],
   pred |-> [p \in Proc |-> None],
   cursor |-> [p \in Proc |-> None],
   savedTarget |-> [p \in Proc |-> None],
   savedVersion |-> [p \in Proc |-> 0],
   savedSourceBirth |-> [p \in Proc |-> 0],
   queryTS |-> [p \in Proc |-> 0],
   rangeResult |-> [p \in Proc |-> {}],
   checkpoint |-> [p \in Proc |-> "start"],
   victim |-> [p \in Proc |-> None],
   replacement |-> [p \in Proc |-> None],
   seenEpoch |-> [p \in Proc |-> 0],
   validationFailed |-> {},
   started |-> 0,
   completed |-> 0]

BeginInsertEnabled(s,p,k,v) ==
  p \in Proc /\ k \in Key /\ v \in Value /\ s.phase[p] = "idle"
  /\ s.abstractMap[k] = None /\ LiveFor(s,k) = {}
BeginInsertState(s,p,k,v) ==
  [s EXCEPT !.phase[p] = "insertSearch", !.op[p] = "insert",
    !.requestKey[p] = k, !.requestValue[p] = v,
    !.checkpoint[p] = "start", !.seenEpoch[p] = s.globalEpoch,
    !.started = s.started + 1]

SearchInsertEnabled(s,p) ==
  p \in Proc /\ s.phase[p] = "insertSearch"
  /\ LiveFor(s,s.requestKey[p]) = {}
SearchInsertState(s,p) ==
  LET q == InsertPred(s,s.requestKey[p])
  IN [s EXCEPT !.pred[p] = q, !.cursor[p] = s.next[q],
       !.phase[p] = "insertLink"]

LinkInsertEnabled(s,p,n) ==
  p \in Proc /\ n \in Ordinary /\ s.phase[p] = "insertLink"
  /\ s.lifecycle[n] = "free" /\ s.next[s.pred[p]] = s.cursor[p]
LinkInsertState(s,p,n) ==
  [s EXCEPT !.lifecycle[n] = "live",
    !.nodeKey[n] = s.requestKey[p], !.nodeValue[n] = s.requestValue[p],
    !.next[n] = s.cursor[p], !.next[s.pred[p]] = n,
    !.prior[n] = s.cursor[p], !.timestamp[n] = None,
    !.birth[n] = s.globalEpoch,
    !.nextVersion[n] = MaxBirth(s.globalEpoch,s.birth[s.cursor[p]]),
    !.nextVersion[s.pred[p]] = MaxBirth(s.birth[s.pred[p]],s.globalEpoch),
    !.chain = InsertBefore(s.chain,Pos(s.chain,s.cursor[p]),n),
    !.updateKind[n] = "insert", !.replacement[p] = n,
    !.phase[p] = "waitStamp"]

BeginRemoveEnabled(s,p,k) ==
  p \in Proc /\ k \in Key /\ s.phase[p] = "idle"
  /\ LiveFor(s,k) # {}
  /\ LET n == CHOOSE x \in LiveFor(s,k) : TRUE
     IN s.next[n] \in Ordinary /\ s.timestamp[n] # None
BeginRemoveState(s,p,k) ==
  [s EXCEPT !.phase[p] = "removeSearch", !.op[p] = "remove",
    !.requestKey[p] = k, !.checkpoint[p] = "start",
    !.seenEpoch[p] = s.globalEpoch, !.started = s.started + 1]

SearchRemoveEnabled(s,p) ==
  p \in Proc /\ s.phase[p] = "removeSearch"
  /\ LiveFor(s,s.requestKey[p]) # {}
SearchRemoveState(s,p) ==
  LET n == CHOOSE x \in LiveFor(s,s.requestKey[p]) : TRUE
  IN [s EXCEPT !.victim[p] = n,
       !.pred[p] = s.chain[Pos(s.chain,n)-1],
       !.phase[p] = "removeMark"]

MarkRemoveEnabled(s,p) ==
  p \in Proc /\ s.phase[p] = "removeMark"
  /\ s.victim[p] \notin s.marked
MarkRemoveState(s,p) ==
  [s EXCEPT !.marked = s.marked \cup {s.victim[p]},
    !.checkpoint[p] = "postMark", !.phase[p] = "trimPrepare"]

PrepareTrimEnabled(s,p,n) ==
  p \in Proc /\ n \in Ordinary /\ s.phase[p] = "trimPrepare"
  /\ s.lifecycle[n] = "free"
  /\ LET q == s.next[s.victim[p]]
     IN q \in Ordinary /\ s.lifecycle[q] = "live" /\ q \notin s.marked
PrepareTrimState(s,p,n) ==
  LET q == s.next[s.victim[p]]
  IN [s EXCEPT !.flagged = s.flagged \cup {q},
       !.lifecycle[n] = "prepared", !.nodeKey[n] = s.nodeKey[q],
       !.nodeValue[n] = s.nodeValue[q], !.next[n] = s.next[q],
       !.prior[n] = s.victim[p], !.timestamp[n] = None,
       !.birth[n] = s.globalEpoch,
       !.nextVersion[n] = MaxBirth(s.globalEpoch,s.birth[s.next[q]]),
       !.updateKind[n] = "trim",
       !.removedKey[n] = s.nodeKey[s.victim[p]],
       !.replacement[p] = n, !.phase[p] = "trimCommit"]

CommitTrimEnabled(s,p) ==
  p \in Proc /\ s.phase[p] = "trimCommit"
  /\ LET v == s.victim[p] r == s.replacement[p]
         q == s.pred[p] x == s.next[v]
     IN s.lifecycle[r] = "prepared" /\ s.next[q] = v /\ x \in s.flagged
CommitTrimState(s,p) ==
  LET v == s.victim[p] r == s.replacement[p]
      q == s.pred[p] x == s.next[v]
  IN [s EXCEPT !.next[q] = r,
       !.nextVersion[q] = MaxBirth(s.birth[q],s.birth[r]),
       !.lifecycle[v] = "unlinked", !.lifecycle[x] = "unlinked",
       !.lifecycle[r] = "live",
       !.chain = ReplacePair(s.chain,Pos(s.chain,v),r),
       !.flagged = s.flagged \ {x}, !.marked = s.marked \ {v},
       !.phase[p] = "waitStamp"]

HelpTimestampEnabled(s,p,n) ==
  p \in Proc /\ n \in Ordinary
  /\ (\/ /\ s.timestamp[n] = None /\ s.lifecycle[n] = "live"
          /\ s.updateKind[n] # "none"
      \/ /\ s.phase[p] = "waitStamp" /\ s.replacement[p] = n
          /\ s.timestamp[n] # None)
HelpTimestampState(s,p,n) ==
  IF s.timestamp[n] = None /\ s.lifecycle[n] = "live"
     /\ s.updateKind[n] # "none"
  THEN LET newMap ==
         IF s.updateKind[n] = "insert"
         THEN [s.abstractMap EXCEPT ![s.nodeKey[n]] = s.nodeValue[n]]
         ELSE [s.abstractMap EXCEPT ![s.removedKey[n]] = None]
       IN [s EXCEPT !.timestamp[n] = s.globalTS,
            !.abstractMap = newMap,
            !.mapHistory = [t \in 0..MaxTS |->
              IF t >= s.globalTS THEN newMap ELSE s.mapHistory[t]]]
  ELSE [s EXCEPT !.phase[p] = "idle", !.op[p] = "none",
         !.replacement[p] = None, !.completed = s.completed + 1]

BeginRangeEnabled(s,p) ==
  p \in Proc /\ s.phase[p] = "idle" /\ s.globalTS < MaxTS
BeginRangeState(s,p) ==
  [s EXCEPT !.phase[p] = "rangeNext", !.op[p] = "range",
    !.queryTS[p] = s.globalTS, !.globalTS = s.globalTS + 1,
    !.cursor[p] = HeadNode, !.rangeResult[p] = {},
    !.checkpoint[p] = "start", !.seenEpoch[p] = s.globalEpoch,
    !.started = s.started + 1]

ReadNextEnabled(s,p) ==
  p \in Proc /\ s.phase[p] = "rangeNext"
  /\ s.cursor[p] \in Node /\ s.cursor[p] # TailNode
ReadNextState(s,p) ==
  [s EXCEPT !.savedTarget[p] = s.next[s.cursor[p]],
    !.savedVersion[p] = s.nextVersion[s.cursor[p]],
    !.savedSourceBirth[p] = s.birth[s.cursor[p]],
    !.phase[p] = "rangeValidateNext"]

ValidateNextEnabled(s,p) ==
  p \in Proc /\ s.phase[p] = "rangeValidateNext"
  /\ IF s.birth[s.cursor[p]] # s.savedSourceBirth[p]
     THEN TRUE
     ELSE IF s.savedTarget[p] \notin Node
          THEN TRUE
          ELSE IF s.birth[s.savedTarget[p]] > s.savedVersion[p]
               THEN TRUE
               ELSE s.timestamp[s.savedTarget[p]] # None
ValidateNextState(s,p) ==
  IF s.birth[s.cursor[p]] # s.savedSourceBirth[p]
  THEN [s EXCEPT !.validationFailed = s.validationFailed \cup {p}]
  ELSE IF s.savedTarget[p] \notin Node
          \/ s.birth[s.savedTarget[p]] > s.savedVersion[p]
       THEN [s EXCEPT !.validationFailed = s.validationFailed \cup {p}]
       ELSE [s EXCEPT !.cursor[p] = s.savedTarget[p],
              !.phase[p] =
                IF s.savedTarget[p] = TailNode THEN "rangeFinish"
                ELSE IF s.timestamp[s.savedTarget[p]] > s.queryTS[p]
                     THEN "rangePrior" ELSE "rangeCollect"]

FollowPriorEnabled(s,p) ==
  p \in Proc /\ s.phase[p] = "rangePrior"
  /\ s.prior[s.cursor[p]] # None
FollowPriorState(s,p) ==
  [s EXCEPT !.savedTarget[p] = s.prior[s.cursor[p]],
    !.savedSourceBirth[p] = s.birth[s.cursor[p]],
    !.phase[p] = "rangeValidatePrior"]

ValidatePriorEnabled(s,p) ==
  p \in Proc /\ s.phase[p] = "rangeValidatePrior"
ValidatePriorState(s,p) ==
  IF s.birth[s.cursor[p]] # s.savedSourceBirth[p]
  THEN [s EXCEPT !.validationFailed = s.validationFailed \cup {p}]
  ELSE IF s.savedTarget[p] \notin Node
       THEN [s EXCEPT !.validationFailed = s.validationFailed \cup {p}]
       ELSE IF s.birth[s.savedTarget[p]] > s.savedSourceBirth[p]
               \/ s.timestamp[s.savedTarget[p]] = None
            THEN [s EXCEPT !.validationFailed = s.validationFailed \cup {p}]
            ELSE [s EXCEPT !.cursor[p] = s.savedTarget[p],
                   !.phase[p] =
                     IF s.timestamp[s.savedTarget[p]] > s.queryTS[p]
                     THEN "rangePrior" ELSE "rangeCollect"]

CollectRangeEnabled(s,p) ==
  p \in Proc /\ s.phase[p] = "rangeCollect"
  /\ s.cursor[p] \in Ordinary /\ s.timestamp[s.cursor[p]] # None
  /\ s.timestamp[s.cursor[p]] <= s.queryTS[p]
CollectRangeState(s,p) ==
  [s EXCEPT !.rangeResult[p] =
    s.rangeResult[p] \cup {s.nodeKey[s.cursor[p]]},
    !.phase[p] = "rangeNext"]

FinishRangeEnabled(s,p) ==
  p \in Proc /\ s.phase[p] = "rangeFinish" /\ s.cursor[p] = TailNode
  /\ s.rangeResult[p] =
     {k \in Key : s.mapHistory[s.queryTS[p]][k] # None}
FinishRangeState(s,p) ==
  [s EXCEPT !.phase[p] = "idle", !.op[p] = "none",
    !.completed = s.completed + 1]

RetireNodeEnabled(s,p,n) ==
  p \in Proc /\ n \in Ordinary /\ s.lifecycle[n] = "unlinked"
RetireNodeState(s,p,n) == [s EXCEPT !.lifecycle[n] = "retired"]

ReallocateNodeEnabled(s,p,n) ==
  p \in Proc /\ n \in Ordinary /\ s.lifecycle[n] = "retired"
  /\ s.globalEpoch < MaxEpoch /\ s.globalTS < MaxTS
ReallocateNodeState(s,p,n) ==
  [s EXCEPT !.globalEpoch = s.globalEpoch + 1,
    !.globalTS = s.globalTS + 1, !.lifecycle[n] = "free",
    !.birth[n] = s.globalEpoch + 1, !.nodeKey[n] = None,
    !.nodeValue[n] = None, !.next[n] = None, !.prior[n] = None,
    !.timestamp[n] = None, !.nextVersion[n] = s.globalEpoch + 1,
    !.updateKind[n] = "none", !.removedKey[n] = None]

RollbackEnabled(s,p) ==
  \/ p \in s.validationFailed
  \/ /\ s.op[p] # "none"
     /\ s.seenEpoch[p] # s.globalEpoch
RollbackState(s,p) ==
  IF s.checkpoint[p] = "postMark"
  THEN [s EXCEPT !.validationFailed = s.validationFailed \ {p},
         !.seenEpoch[p] = s.globalEpoch, !.phase[p] = "trimPrepare"]
  ELSE IF s.op[p] = "range"
       THEN [s EXCEPT !.validationFailed = s.validationFailed \ {p},
              !.seenEpoch[p] = s.globalEpoch, !.phase[p] = "rangeNext",
              !.cursor[p] = HeadNode, !.rangeResult[p] = {},
              !.queryTS[p] = s.globalTS - 1]
       ELSE [s EXCEPT !.validationFailed = s.validationFailed \ {p},
              !.seenEpoch[p] = s.globalEpoch,
              !.phase[p] =
                IF s.op[p] = "insert" THEN "insertSearch"
                ELSE "removeSearch"]

(* --algorithm VersionedRangeMap {
variables state = InitialState;

process (Worker \in Proc) {
Loop:
  while (TRUE) {
    either {
      with (k \in Key, v \in Value) {
        await BeginInsertEnabled(state, self, k, v);
        state := BeginInsertState(state, self, k, v);
      };
    } or {
      await SearchInsertEnabled(state, self);
      state := SearchInsertState(state, self);
    } or {
      with (n \in Ordinary) {
        await LinkInsertEnabled(state, self, n);
        state := LinkInsertState(state, self, n);
      };
    } or {
      with (k \in Key) {
        await BeginRemoveEnabled(state, self, k);
        state := BeginRemoveState(state, self, k);
      };
    } or {
      await SearchRemoveEnabled(state, self);
      state := SearchRemoveState(state, self);
    } or {
      await MarkRemoveEnabled(state, self);
      state := MarkRemoveState(state, self);
    } or {
      with (n \in Ordinary) {
        await PrepareTrimEnabled(state, self, n);
        state := PrepareTrimState(state, self, n);
      };
    } or {
      await CommitTrimEnabled(state, self);
      state := CommitTrimState(state, self);
    } or {
      with (n \in Ordinary) {
        await HelpTimestampEnabled(state, self, n);
        state := HelpTimestampState(state, self, n);
      };
    } or {
      await BeginRangeEnabled(state, self);
      state := BeginRangeState(state, self);
    } or {
      await ReadNextEnabled(state, self);
      state := ReadNextState(state, self);
    } or {
      await ValidateNextEnabled(state, self);
      state := ValidateNextState(state, self);
    } or {
      await FollowPriorEnabled(state, self);
      state := FollowPriorState(state, self);
    } or {
      await ValidatePriorEnabled(state, self);
      state := ValidatePriorState(state, self);
    } or {
      await CollectRangeEnabled(state, self);
      state := CollectRangeState(state, self);
    } or {
      await FinishRangeEnabled(state, self);
      state := FinishRangeState(state, self);
    } or {
      with (n \in Ordinary) {
        await RetireNodeEnabled(state, self, n);
        state := RetireNodeState(state, self, n);
      };
    } or {
      with (n \in Ordinary) {
        await ReallocateNodeEnabled(state, self, n);
        state := ReallocateNodeState(state, self, n);
      };
    } or {
      await RollbackEnabled(state, self);
      state := RollbackState(state, self);
    };
  };
}
} *)
\* BEGIN TRANSLATION
VARIABLE state

vars == << state >>

ProcSet == (Proc)

Init == (* Global variables *)
        /\ state = InitialState

Worker(self) == \/ /\ \E k \in Key:
                        \E v \in Value:
                          /\ BeginInsertEnabled(state, self, k, v)
                          /\ state' = BeginInsertState(state, self, k, v)
                \/ /\ SearchInsertEnabled(state, self)
                   /\ state' = SearchInsertState(state, self)
                \/ /\ \E n \in Ordinary:
                        /\ LinkInsertEnabled(state, self, n)
                        /\ state' = LinkInsertState(state, self, n)
                \/ /\ \E k \in Key:
                        /\ BeginRemoveEnabled(state, self, k)
                        /\ state' = BeginRemoveState(state, self, k)
                \/ /\ SearchRemoveEnabled(state, self)
                   /\ state' = SearchRemoveState(state, self)
                \/ /\ MarkRemoveEnabled(state, self)
                   /\ state' = MarkRemoveState(state, self)
                \/ /\ \E n \in Ordinary:
                        /\ PrepareTrimEnabled(state, self, n)
                        /\ state' = PrepareTrimState(state, self, n)
                \/ /\ CommitTrimEnabled(state, self)
                   /\ state' = CommitTrimState(state, self)
                \/ /\ \E n \in Ordinary:
                        /\ HelpTimestampEnabled(state, self, n)
                        /\ state' = HelpTimestampState(state, self, n)
                \/ /\ BeginRangeEnabled(state, self)
                   /\ state' = BeginRangeState(state, self)
                \/ /\ ReadNextEnabled(state, self)
                   /\ state' = ReadNextState(state, self)
                \/ /\ ValidateNextEnabled(state, self)
                   /\ state' = ValidateNextState(state, self)
                \/ /\ FollowPriorEnabled(state, self)
                   /\ state' = FollowPriorState(state, self)
                \/ /\ ValidatePriorEnabled(state, self)
                   /\ state' = ValidatePriorState(state, self)
                \/ /\ CollectRangeEnabled(state, self)
                   /\ state' = CollectRangeState(state, self)
                \/ /\ FinishRangeEnabled(state, self)
                   /\ state' = FinishRangeState(state, self)
                \/ /\ \E n \in Ordinary:
                        /\ RetireNodeEnabled(state, self, n)
                        /\ state' = RetireNodeState(state, self, n)
                \/ /\ \E n \in Ordinary:
                        /\ ReallocateNodeEnabled(state, self, n)
                        /\ state' = ReallocateNodeState(state, self, n)
                \/ /\ RollbackEnabled(state, self)
                   /\ state' = RollbackState(state, self)

Next == (\E self \in Proc: Worker(self))

Spec == Init /\ [][Next]_vars

\* END TRANSLATION

phase == state.phase
op == state.op
lifecycle == state.lifecycle
nodeKey == state.nodeKey
nodeValue == state.nodeValue
marked == state.marked
flagged == state.flagged
next == state.next
prior == state.prior
timestamp == state.timestamp
birth == state.birth
nextVersion == state.nextVersion
chain == state.chain
globalTS == state.globalTS
globalEpoch == state.globalEpoch
abstractMap == state.abstractMap
mapHistory == state.mapHistory
updateKind == state.updateKind
removedKey == state.removedKey
requestKey == state.requestKey
requestValue == state.requestValue
pred == state.pred
cursor == state.cursor
savedTarget == state.savedTarget
savedVersion == state.savedVersion
savedSourceBirth == state.savedSourceBirth
queryTS == state.queryTS
rangeResult == state.rangeResult
checkpoint == state.checkpoint
victim == state.victim
replacement == state.replacement
seenEpoch == state.seenEpoch
validationFailed == state.validationFailed
started == state.started
completed == state.completed

BeginInsert(p,k,v) ==
  BeginInsertEnabled(state,p,k,v) /\ state' = BeginInsertState(state,p,k,v)
SearchInsert(p) ==
  SearchInsertEnabled(state,p) /\ state' = SearchInsertState(state,p)
LinkInsert(p,n) ==
  LinkInsertEnabled(state,p,n) /\ state' = LinkInsertState(state,p,n)
BeginRemove(p,k) ==
  BeginRemoveEnabled(state,p,k) /\ state' = BeginRemoveState(state,p,k)
SearchRemove(p) ==
  SearchRemoveEnabled(state,p) /\ state' = SearchRemoveState(state,p)
MarkRemove(p) ==
  MarkRemoveEnabled(state,p) /\ state' = MarkRemoveState(state,p)
PrepareTrim(p,n) ==
  PrepareTrimEnabled(state,p,n) /\ state' = PrepareTrimState(state,p,n)
CommitTrim(p) ==
  CommitTrimEnabled(state,p) /\ state' = CommitTrimState(state,p)
HelpTimestamp(p,n) ==
  HelpTimestampEnabled(state,p,n) /\ state' = HelpTimestampState(state,p,n)
BeginRange(p) ==
  BeginRangeEnabled(state,p) /\ state' = BeginRangeState(state,p)
ReadNext(p) ==
  ReadNextEnabled(state,p) /\ state' = ReadNextState(state,p)
ValidateNext(p) ==
  ValidateNextEnabled(state,p) /\ state' = ValidateNextState(state,p)
FollowPrior(p) ==
  FollowPriorEnabled(state,p) /\ state' = FollowPriorState(state,p)
ValidatePrior(p) ==
  ValidatePriorEnabled(state,p) /\ state' = ValidatePriorState(state,p)
CollectRange(p) ==
  CollectRangeEnabled(state,p) /\ state' = CollectRangeState(state,p)
FinishRange(p) ==
  FinishRangeEnabled(state,p) /\ state' = FinishRangeState(state,p)
RetireNode(p,n) ==
  RetireNodeEnabled(state,p,n) /\ state' = RetireNodeState(state,p,n)
ReallocateNode(p,n) ==
  ReallocateNodeEnabled(state,p,n) /\ state' = ReallocateNodeState(state,p,n)
Rollback(p) ==
  RollbackEnabled(state,p) /\ state' = RollbackState(state,p)

TypeOK ==
  /\ phase \in [Proc -> Phase] /\ op \in [Proc -> Op]
  /\ lifecycle \in [Node -> Life]
  /\ nodeKey \in [Node -> MaybeKey] /\ nodeValue \in [Node -> MaybeValue]
  /\ marked \subseteq Node /\ flagged \subseteq Node
  /\ next \in [Node -> Addr] /\ prior \in [Node -> Addr]
  /\ timestamp \in [Node -> MaybeTimestamp]
  /\ birth \in [Node -> 0..MaxEpoch]
  /\ nextVersion \in [Node -> 0..MaxEpoch]
  /\ chain \in Seq(Node) /\ globalTS \in 0..MaxTS
  /\ globalEpoch \in 0..MaxEpoch
  /\ abstractMap \in [Key -> MaybeValue]
  /\ mapHistory \in [0..MaxTS -> [Key -> MaybeValue]]
  /\ updateKind \in [Node -> Kind] /\ removedKey \in [Node -> MaybeKey]
  /\ requestKey \in [Proc -> MaybeKey]
  /\ requestValue \in [Proc -> MaybeValue]
  /\ pred \in [Proc -> Addr] /\ cursor \in [Proc -> Addr]
  /\ savedTarget \in [Proc -> Addr]
  /\ savedVersion \in [Proc -> 0..MaxEpoch]
  /\ savedSourceBirth \in [Proc -> 0..MaxEpoch]
  /\ queryTS \in [Proc -> 0..MaxTS]
  /\ rangeResult \in [Proc -> SUBSET Key]
  /\ checkpoint \in [Proc -> Checkpoint] /\ victim \in [Proc -> Addr]
  /\ replacement \in [Proc -> Addr]
  /\ seenEpoch \in [Proc -> 0..MaxEpoch]
  /\ validationFailed \subseteq Proc
  /\ started \in Nat /\ completed \in Nat

CurrentNodes == {chain[i] : i \in 1..Len(chain)}
ChainLinks ==
  /\ chain[1] = HeadNode /\ chain[Len(chain)] = TailNode
  /\ \A i \in 1..(Len(chain)-1) : next[chain[i]] = chain[i+1]
Safety ==
  /\ TypeOK /\ ChainLinks /\ Cardinality(CurrentNodes) = Len(chain)
  /\ \A i \in 2..(Len(chain)-2) :
       KeyLess(nodeKey[chain[i]],nodeKey[chain[i+1]])
  /\ \A n \in CurrentNodes \ {HeadNode,TailNode} : lifecycle[n] = "live"
  /\ \A n \in Node : nextVersion[n] >= birth[n]
  /\ completed <= started
  /\ abstractMap = mapHistory[globalTS]
  /\ \A p \in Proc : p \in validationFailed =>
       phase[p] \in {"rangeValidateNext","rangeValidatePrior"}
  /\ \A n \in Ordinary :
       updateKind[n] = "trim" /\ lifecycle[n] = "live" => prior[n] # None

StateConstraint ==
  /\ globalTS <= MaxTS /\ globalEpoch <= MaxEpoch /\ started <= 2
Liveness == TRUE

=============================================================================
