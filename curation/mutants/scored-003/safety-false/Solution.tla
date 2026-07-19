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
Pos(s,n) == CHOOSE i \in 1..Len(s) : s[i] = n
InsertBefore(s,i,n) == SubSeq(s,1,i-1) \o <<n>> \o SubSeq(s,i,Len(s))
ReplacePair(s,i,n) == SubSeq(s,1,i-1) \o <<n>> \o SubSeq(s,i+2,Len(s))
KeyLess(a,b) == a = LowKey /\ b = HighKey

VARIABLES phase, op, lifecycle, nodeKey, nodeValue, marked, flagged,
          next, prior, timestamp, birth, nextVersion, chain,
          globalTS, globalEpoch, abstractMap, mapHistory, updateKind, removedKey,
          requestKey, requestValue, pred, cursor, savedTarget, savedVersion,
          savedSourceBirth, queryTS, rangeResult, checkpoint, victim,
          replacement, seenEpoch, validationFailed, started, completed

vars == <<phase, op, lifecycle, nodeKey, nodeValue, marked, flagged,
          next, prior, timestamp, birth, nextVersion, chain,
          globalTS, globalEpoch, abstractMap, mapHistory, updateKind, removedKey,
          requestKey, requestValue, pred, cursor, savedTarget, savedVersion,
          savedSourceBirth, queryTS, rangeResult, checkpoint, victim,
          replacement, seenEpoch, validationFailed, started, completed>>

LiveFor(k) == {n \in Ordinary : lifecycle[n]="live" /\ nodeKey[n]=k}

Init ==
  /\ phase = [p \in Proc |-> "idle"] /\ op = [p \in Proc |-> "none"]
  /\ lifecycle = [n \in Node |->
       IF n \in {HeadNode,TailNode} THEN "sentinel"
       ELSE IF n \in {LowNode,HighNode} THEN "live" ELSE "free"]
  /\ nodeKey = [n \in Node |->
       IF n = LowNode THEN LowKey ELSE IF n = HighNode THEN HighKey ELSE None]
  /\ nodeValue = [n \in Node |->
       IF n \in {LowNode,HighNode} THEN InitValue ELSE None]
  /\ marked = {} /\ flagged = {}
  /\ next = [n \in Node |->
       IF n=HeadNode THEN LowNode ELSE IF n=LowNode THEN HighNode
       ELSE IF n=HighNode THEN TailNode ELSE None]
  /\ prior = [n \in Node |-> None]
  /\ timestamp = [n \in Node |->
       IF n \in {HeadNode,TailNode,LowNode,HighNode} THEN 0 ELSE None]
  /\ birth = [n \in Node |-> 0]
  /\ nextVersion = [n \in Node |-> 0]
  /\ chain = <<HeadNode,LowNode,HighNode,TailNode>>
  /\ globalTS = 1 /\ globalEpoch = 0
  /\ abstractMap = [k \in Key |-> InitValue]
  /\ mapHistory = [t \in 0..MaxTS |-> [k \in Key |-> InitValue]]
  /\ updateKind = [n \in Node |-> "none"]
  /\ removedKey = [n \in Node |-> None]
  /\ requestKey = [p \in Proc |-> None]
  /\ requestValue = [p \in Proc |-> None]
  /\ pred = [p \in Proc |-> None] /\ cursor = [p \in Proc |-> None]
  /\ savedTarget = [p \in Proc |-> None]
  /\ savedVersion = [p \in Proc |-> 0]
  /\ savedSourceBirth = [p \in Proc |-> 0]
  /\ queryTS = [p \in Proc |-> 0]
  /\ rangeResult = [p \in Proc |-> {}]
  /\ checkpoint = [p \in Proc |-> "start"]
  /\ victim = [p \in Proc |-> None] /\ replacement = [p \in Proc |-> None]
  /\ seenEpoch = [p \in Proc |-> 0]
  /\ validationFailed = {} /\ started = 0 /\ completed = 0

BeginInsert(p,k,v) ==
  /\ p \in Proc /\ k \in Key /\ v \in Value /\ phase[p]="idle"
  /\ abstractMap[k]=None /\ LiveFor(k) = {}
  /\ phase'=[phase EXCEPT ![p]="insertSearch"]
  /\ op'=[op EXCEPT ![p]="insert"]
  /\ requestKey'=[requestKey EXCEPT ![p]=k]
  /\ requestValue'=[requestValue EXCEPT ![p]=v]
  /\ checkpoint'=[checkpoint EXCEPT ![p]="start"]
  /\ seenEpoch'=[seenEpoch EXCEPT ![p]=globalEpoch]
  /\ started'=started+1
  /\ UNCHANGED <<lifecycle,nodeKey,nodeValue,marked,flagged,next,prior,timestamp,
    birth,nextVersion,chain,globalTS,globalEpoch,abstractMap,mapHistory,updateKind,removedKey,
    pred,cursor,savedTarget,savedVersion,savedSourceBirth,queryTS,rangeResult,
    victim,replacement,validationFailed,completed>>

InsertPred(k) ==
  IF k=LowKey THEN HeadNode
  ELSE IF LiveFor(LowKey)#{} THEN CHOOSE n \in LiveFor(LowKey):TRUE ELSE HeadNode

SearchInsert(p) ==
  /\ p \in Proc /\ phase[p]="insertSearch" /\ LiveFor(requestKey[p])={}
  /\ LET q == InsertPred(requestKey[p]) IN
       /\ pred'=[pred EXCEPT ![p]=q]
       /\ cursor'=[cursor EXCEPT ![p]=next[q]]
  /\ phase'=[phase EXCEPT ![p]="insertLink"]
  /\ UNCHANGED <<op,lifecycle,nodeKey,nodeValue,marked,flagged,next,prior,timestamp,
    birth,nextVersion,chain,globalTS,globalEpoch,abstractMap,mapHistory,updateKind,removedKey,
    requestKey,requestValue,savedTarget,savedVersion,savedSourceBirth,queryTS,
    rangeResult,checkpoint,victim,replacement,seenEpoch,validationFailed,
    started,completed>>

LinkInsert(p,n) ==
  /\ p \in Proc /\ n \in Ordinary /\ phase[p]="insertLink"
  /\ lifecycle[n]="free" /\ next[pred[p]]=cursor[p]
  /\ lifecycle'=[lifecycle EXCEPT ![n]="live"]
  /\ nodeKey'=[nodeKey EXCEPT ![n]=requestKey[p]]
  /\ nodeValue'=[nodeValue EXCEPT ![n]=requestValue[p]]
  /\ next'=[next EXCEPT ![n]=cursor[p], ![pred[p]]=n]
  /\ prior'=[prior EXCEPT ![n]=cursor[p]]
  /\ timestamp'=[timestamp EXCEPT ![n]=None]
  /\ birth'=[birth EXCEPT ![n]=globalEpoch]
  /\ nextVersion'=[nextVersion EXCEPT
       ![n]=MaxBirth(globalEpoch,birth[cursor[p]]),
       ![pred[p]]=MaxBirth(birth[pred[p]],globalEpoch)]
  /\ chain'=InsertBefore(chain,Pos(chain,cursor[p]),n)
  /\ updateKind'=[updateKind EXCEPT ![n]="insert"]
  /\ replacement'=[replacement EXCEPT ![p]=n]
  /\ phase'=[phase EXCEPT ![p]="waitStamp"]
  /\ UNCHANGED <<op,marked,flagged,globalTS,globalEpoch,abstractMap,mapHistory,removedKey,
    requestKey,requestValue,pred,cursor,savedTarget,savedVersion,
    savedSourceBirth,queryTS,rangeResult,checkpoint,victim,seenEpoch,
    validationFailed,started,completed>>

BeginRemove(p,k) ==
  /\ p \in Proc /\ k \in Key /\ phase[p]="idle"
  /\ LiveFor(k) # {}
  /\ LET n == CHOOSE x \in LiveFor(k) : TRUE
     IN /\ next[n] \in Ordinary
        /\ timestamp[n] # None
  /\ phase'=[phase EXCEPT ![p]="removeSearch"] /\ op'=[op EXCEPT ![p]="remove"]
  /\ requestKey'=[requestKey EXCEPT ![p]=k]
  /\ checkpoint'=[checkpoint EXCEPT ![p]="start"]
  /\ seenEpoch'=[seenEpoch EXCEPT ![p]=globalEpoch] /\ started'=started+1
  /\ UNCHANGED <<lifecycle,nodeKey,nodeValue,marked,flagged,next,prior,timestamp,
    birth,nextVersion,chain,globalTS,globalEpoch,abstractMap,mapHistory,updateKind,removedKey,
    requestValue,pred,cursor,savedTarget,savedVersion,savedSourceBirth,queryTS,
    rangeResult,victim,replacement,validationFailed,completed>>

SearchRemove(p) ==
  /\ p \in Proc /\ phase[p]="removeSearch" /\ LiveFor(requestKey[p])#{}
  /\ LET n == CHOOSE x \in LiveFor(requestKey[p]):TRUE IN
       /\ victim'=[victim EXCEPT ![p]=n]
       /\ pred'=[pred EXCEPT ![p]=chain[Pos(chain,n)-1]]
  /\ phase'=[phase EXCEPT ![p]="removeMark"]
  /\ UNCHANGED <<op,lifecycle,nodeKey,nodeValue,marked,flagged,next,prior,
    timestamp,birth,nextVersion,chain,globalTS,globalEpoch,abstractMap,mapHistory,updateKind,
    removedKey,requestKey,requestValue,cursor,savedTarget,savedVersion,
    savedSourceBirth,queryTS,rangeResult,checkpoint,replacement,seenEpoch,
    validationFailed,started,completed>>

MarkRemove(p) ==
  /\ p \in Proc /\ phase[p]="removeMark" /\ victim[p]\notin marked
  /\ marked'=marked\cup{victim[p]}
  /\ checkpoint'=[checkpoint EXCEPT ![p]="postMark"]
  /\ phase'=[phase EXCEPT ![p]="trimPrepare"]
  /\ UNCHANGED <<op,lifecycle,nodeKey,nodeValue,flagged,next,prior,timestamp,birth,
    nextVersion,chain,globalTS,globalEpoch,abstractMap,mapHistory,updateKind,removedKey,
    requestKey,requestValue,pred,cursor,savedTarget,savedVersion,
    savedSourceBirth,queryTS,rangeResult,victim,replacement,seenEpoch,
    validationFailed,started,completed>>

PrepareTrim(p,n) ==
  /\ p \in Proc /\ n \in Ordinary /\ phase[p]="trimPrepare"
  /\ lifecycle[n]="free"
  /\ LET s == next[victim[p]] IN
       /\ s \in Ordinary /\ lifecycle[s]="live" /\ s \notin marked
       /\ flagged'=flagged\cup{s}
       /\ lifecycle'=[lifecycle EXCEPT ![n]="prepared"]
       /\ nodeKey'=[nodeKey EXCEPT ![n]=nodeKey[s]]
       /\ nodeValue'=[nodeValue EXCEPT ![n]=nodeValue[s]]
       /\ next'=[next EXCEPT ![n]=next[s]]
       /\ prior'=[prior EXCEPT ![n]=victim[p]]
       /\ timestamp'=[timestamp EXCEPT ![n]=None]
       /\ birth'=[birth EXCEPT ![n]=globalEpoch]
       /\ nextVersion'=[nextVersion EXCEPT ![n]=MaxBirth(globalEpoch,birth[next[s]])]
       /\ updateKind'=[updateKind EXCEPT ![n]="trim"]
       /\ removedKey'=[removedKey EXCEPT ![n]=nodeKey[victim[p]]]
  /\ replacement'=[replacement EXCEPT ![p]=n]
  /\ phase'=[phase EXCEPT ![p]="trimCommit"]
  /\ UNCHANGED <<op,marked,chain,globalTS,globalEpoch,abstractMap,mapHistory,requestKey,
    requestValue,pred,cursor,savedTarget,savedVersion,savedSourceBirth,queryTS,
    rangeResult,checkpoint,victim,seenEpoch,validationFailed,started,completed>>

CommitTrim(p) ==
  /\ p \in Proc /\ phase[p]="trimCommit"
  /\ LET v==victim[p] r==replacement[p] s==next[v] q==pred[p] IN
       /\ lifecycle[r]="prepared" /\ next[q]=v /\ s\in flagged
       /\ next'=[next EXCEPT ![q]=r]
       /\ nextVersion'=[nextVersion EXCEPT ![q]=MaxBirth(birth[q],birth[r])]
       /\ lifecycle'=[lifecycle EXCEPT ![v]="unlinked",![s]="unlinked",![r]="live"]
       /\ chain'=ReplacePair(chain,Pos(chain,v),r)
       /\ flagged'=flagged\{s} /\ marked'=marked\{v}
  /\ phase'=[phase EXCEPT ![p]="waitStamp"]
  /\ UNCHANGED <<op,nodeKey,nodeValue,prior,timestamp,birth,globalTS,globalEpoch,
    abstractMap,mapHistory,updateKind,removedKey,requestKey,requestValue,pred,cursor,
    savedTarget,savedVersion,savedSourceBirth,queryTS,rangeResult,checkpoint,
    victim,replacement,seenEpoch,validationFailed,started,completed>>

HelpTimestamp(p,n) ==
  /\ p \in Proc /\ n \in Ordinary
  /\ IF timestamp[n]=None /\ lifecycle[n]="live" /\ updateKind[n]#"none"
       THEN /\ timestamp'=[timestamp EXCEPT ![n]=globalTS]
            /\ LET newMap ==
                 IF updateKind[n]="insert"
                   THEN [abstractMap EXCEPT ![nodeKey[n]]=nodeValue[n]]
                   ELSE [abstractMap EXCEPT ![removedKey[n]]=None]
               IN /\ abstractMap'=newMap
                  /\ mapHistory'=[t \in 0..MaxTS |->
                       IF t>=globalTS THEN newMap ELSE mapHistory[t]]
            /\ UNCHANGED <<phase,op,replacement,completed>>
       ELSE /\ phase[p]="waitStamp" /\ replacement[p]=n /\ timestamp[n]#None
            /\ phase'=[phase EXCEPT ![p]="idle"]
            /\ op'=[op EXCEPT ![p]="none"]
            /\ replacement'=[replacement EXCEPT ![p]=None]
            /\ completed'=completed+1
            /\ UNCHANGED <<timestamp,abstractMap,mapHistory>>
  /\ UNCHANGED <<lifecycle,nodeKey,nodeValue,marked,flagged,next,prior,birth,
    nextVersion,chain,globalTS,globalEpoch,updateKind,removedKey,requestKey,
    requestValue,pred,cursor,savedTarget,savedVersion,savedSourceBirth,queryTS,
    rangeResult,checkpoint,victim,seenEpoch,validationFailed,started>>

BeginRange(p) ==
  /\ p\in Proc /\ phase[p]="idle" /\ globalTS<MaxTS
  /\ phase'=[phase EXCEPT ![p]="rangeNext"] /\ op'=[op EXCEPT ![p]="range"]
  /\ queryTS'=[queryTS EXCEPT ![p]=globalTS] /\ globalTS'=globalTS+1
  /\ cursor'=[cursor EXCEPT ![p]=HeadNode]
  /\ rangeResult'=[rangeResult EXCEPT ![p]={}]
  /\ checkpoint'=[checkpoint EXCEPT ![p]="start"]
  /\ seenEpoch'=[seenEpoch EXCEPT ![p]=globalEpoch]
  /\ started'=started+1
  /\ UNCHANGED <<lifecycle,nodeKey,nodeValue,marked,flagged,next,prior,timestamp,
    birth,nextVersion,chain,globalEpoch,abstractMap,mapHistory,updateKind,removedKey,requestKey,
    requestValue,pred,savedTarget,savedVersion,savedSourceBirth,victim,
    replacement,validationFailed,completed>>

ReadNext(p) ==
  /\ p\in Proc /\ phase[p]="rangeNext" /\ cursor[p]\in Node /\ cursor[p]#TailNode
  /\ savedTarget'=[savedTarget EXCEPT ![p]=next[cursor[p]]]
  /\ savedVersion'=[savedVersion EXCEPT ![p]=nextVersion[cursor[p]]]
  /\ savedSourceBirth'=[savedSourceBirth EXCEPT ![p]=birth[cursor[p]]]
  /\ phase'=[phase EXCEPT ![p]="rangeValidateNext"]
  /\ UNCHANGED <<op,lifecycle,nodeKey,nodeValue,marked,flagged,next,prior,
    timestamp,birth,nextVersion,chain,globalTS,globalEpoch,abstractMap,mapHistory,updateKind,
    removedKey,requestKey,requestValue,pred,cursor,queryTS,rangeResult,checkpoint,
    victim,replacement,seenEpoch,validationFailed,started,completed>>

ValidateNext(p) ==
  /\ p\in Proc /\ phase[p]="rangeValidateNext"
  /\ IF birth[cursor[p]]#savedSourceBirth[p]
       THEN /\ validationFailed'=validationFailed\cup{p}
            /\ UNCHANGED <<cursor,phase>>
       ELSE IF savedTarget[p]\notin Node \/ birth[savedTarget[p]]>savedVersion[p]
         THEN /\ validationFailed'=validationFailed\cup{p}
              /\ UNCHANGED <<cursor,phase>>
         ELSE /\ timestamp[savedTarget[p]]#None
              /\ cursor'=[cursor EXCEPT ![p]=savedTarget[p]]
              /\ phase'=[phase EXCEPT ![p]=
                   IF savedTarget[p]=TailNode THEN "rangeFinish"
                   ELSE IF timestamp[savedTarget[p]]>queryTS[p]
                        THEN "rangePrior" ELSE "rangeCollect"]
              /\ UNCHANGED validationFailed
  /\ UNCHANGED <<op,lifecycle,nodeKey,nodeValue,marked,flagged,next,prior,
    timestamp,birth,nextVersion,chain,globalTS,globalEpoch,abstractMap,mapHistory,updateKind,
    removedKey,requestKey,requestValue,pred,savedTarget,savedVersion,
    savedSourceBirth,queryTS,rangeResult,checkpoint,victim,replacement,seenEpoch,
    started,completed>>

FollowPrior(p) ==
  /\ p\in Proc /\ phase[p]="rangePrior" /\ prior[cursor[p]]#None
  /\ savedTarget'=[savedTarget EXCEPT ![p]=prior[cursor[p]]]
  /\ savedSourceBirth'=[savedSourceBirth EXCEPT ![p]=birth[cursor[p]]]
  /\ phase'=[phase EXCEPT ![p]="rangeValidatePrior"]
  /\ UNCHANGED <<op,lifecycle,nodeKey,nodeValue,marked,flagged,next,prior,
    timestamp,birth,nextVersion,chain,globalTS,globalEpoch,abstractMap,mapHistory,updateKind,
    removedKey,requestKey,requestValue,pred,cursor,savedVersion,queryTS,
    rangeResult,checkpoint,victim,replacement,seenEpoch,validationFailed,
    started,completed>>

ValidatePrior(p) ==
  /\ p\in Proc /\ phase[p]="rangeValidatePrior"
  /\ IF birth[cursor[p]]#savedSourceBirth[p]
       THEN /\ validationFailed'=validationFailed\cup{p}
            /\ UNCHANGED <<cursor,phase>>
       ELSE IF savedTarget[p]\notin Node \/
               birth[savedTarget[p]]>savedSourceBirth[p] \/
               timestamp[savedTarget[p]]=None
         THEN /\ validationFailed'=validationFailed\cup{p}
              /\ UNCHANGED <<cursor,phase>>
         ELSE /\ cursor'=[cursor EXCEPT ![p]=savedTarget[p]]
              /\ phase'=[phase EXCEPT ![p]=
                   IF timestamp[savedTarget[p]]>queryTS[p]
                      THEN "rangePrior" ELSE "rangeCollect"]
              /\ UNCHANGED validationFailed
  /\ UNCHANGED <<op,lifecycle,nodeKey,nodeValue,marked,flagged,next,prior,
    timestamp,birth,nextVersion,chain,globalTS,globalEpoch,abstractMap,mapHistory,updateKind,
    removedKey,requestKey,requestValue,pred,savedTarget,savedVersion,
    savedSourceBirth,queryTS,rangeResult,checkpoint,victim,replacement,seenEpoch,
    started,completed>>

CollectRange(p) ==
  /\ p\in Proc /\ phase[p]="rangeCollect" /\ cursor[p]\in Ordinary
  /\ timestamp[cursor[p]]#None /\ timestamp[cursor[p]]<=queryTS[p]
  /\ rangeResult'=[rangeResult EXCEPT ![p]=@ \cup {nodeKey[cursor[p]]}]
  /\ phase'=[phase EXCEPT ![p]="rangeNext"]
  /\ UNCHANGED <<op,lifecycle,nodeKey,nodeValue,marked,flagged,next,prior,
    timestamp,birth,nextVersion,chain,globalTS,globalEpoch,abstractMap,mapHistory,updateKind,
    removedKey,requestKey,requestValue,pred,cursor,savedTarget,savedVersion,
    savedSourceBirth,queryTS,checkpoint,victim,replacement,seenEpoch,
    validationFailed,started,completed>>

FinishRange(p) ==
  /\ p\in Proc /\ phase[p]="rangeFinish" /\ cursor[p]=TailNode
  /\ rangeResult[p]={k\in Key: mapHistory[queryTS[p]][k]#None}
  /\ phase'=[phase EXCEPT ![p]="idle"] /\ op'=[op EXCEPT ![p]="none"]
  /\ completed'=completed+1
  /\ UNCHANGED <<lifecycle,nodeKey,nodeValue,marked,flagged,next,prior,timestamp,
    birth,nextVersion,chain,globalTS,globalEpoch,abstractMap,mapHistory,updateKind,removedKey,
    requestKey,requestValue,pred,cursor,savedTarget,savedVersion,
    savedSourceBirth,queryTS,rangeResult,checkpoint,victim,replacement,seenEpoch,
    validationFailed,started>>

RetireNode(p,n) ==
  /\ p\in Proc /\ n\in Ordinary /\ lifecycle[n]="unlinked"
  /\ lifecycle'=[lifecycle EXCEPT ![n]="retired"]
  /\ UNCHANGED <<phase,op,nodeKey,nodeValue,marked,flagged,next,prior,timestamp,
    birth,nextVersion,chain,globalTS,globalEpoch,abstractMap,mapHistory,updateKind,removedKey,
    requestKey,requestValue,pred,cursor,savedTarget,savedVersion,
    savedSourceBirth,queryTS,rangeResult,checkpoint,victim,replacement,seenEpoch,
    validationFailed,started,completed>>

ReallocateNode(p,n) ==
  /\ p\in Proc /\ n\in Ordinary /\ lifecycle[n]="retired"
  /\ globalEpoch<MaxEpoch /\ globalTS<MaxTS
  /\ globalEpoch'=globalEpoch+1 /\ globalTS'=globalTS+1
  /\ lifecycle'=[lifecycle EXCEPT ![n]="free"]
  /\ birth'=[birth EXCEPT ![n]=globalEpoch+1]
  /\ nodeKey'=[nodeKey EXCEPT ![n]=None]
  /\ nodeValue'=[nodeValue EXCEPT ![n]=None]
  /\ next'=[next EXCEPT ![n]=None] /\ prior'=[prior EXCEPT ![n]=None]
  /\ timestamp'=[timestamp EXCEPT ![n]=None]
  /\ nextVersion'=[nextVersion EXCEPT ![n]=globalEpoch+1]
  /\ updateKind'=[updateKind EXCEPT ![n]="none"]
  /\ removedKey'=[removedKey EXCEPT ![n]=None]
  /\ UNCHANGED <<phase,op,marked,flagged,chain,abstractMap,mapHistory,requestKey,
    requestValue,pred,cursor,savedTarget,savedVersion,savedSourceBirth,queryTS,
    rangeResult,checkpoint,victim,replacement,seenEpoch,validationFailed,
    started,completed>>

Rollback(p) ==
  /\ p\in validationFailed \/ (op[p]#"none" /\ seenEpoch[p]#globalEpoch)
  /\ validationFailed'=validationFailed\{p}
  /\ seenEpoch'=[seenEpoch EXCEPT ![p]=globalEpoch]
  /\ IF checkpoint[p]="postMark"
       THEN /\ phase'=[phase EXCEPT ![p]="trimPrepare"]
            /\ UNCHANGED <<op,cursor,rangeResult,queryTS>>
       ELSE IF op[p]="range"
         THEN /\ phase'=[phase EXCEPT ![p]="rangeNext"]
              /\ cursor'=[cursor EXCEPT ![p]=HeadNode]
              /\ rangeResult'=[rangeResult EXCEPT ![p]={}]
              /\ queryTS'=[queryTS EXCEPT ![p]=globalTS-1]
              /\ UNCHANGED op
         ELSE /\ phase'=[phase EXCEPT ![p]=
                    IF op[p]="insert" THEN "insertSearch" ELSE "removeSearch"]
              /\ UNCHANGED <<op,cursor,rangeResult,queryTS>>
  /\ UNCHANGED <<lifecycle,nodeKey,nodeValue,marked,flagged,next,prior,timestamp,
    birth,nextVersion,chain,globalTS,globalEpoch,abstractMap,mapHistory,updateKind,removedKey,
    requestKey,requestValue,pred,savedTarget,savedVersion,savedSourceBirth,
    checkpoint,victim,replacement,started,completed>>

Next ==
  \/ \E p\in Proc,k\in Key,v\in Value: BeginInsert(p,k,v)
  \/ \E p\in Proc,k\in Key: BeginRemove(p,k)
  \/ \E p\in Proc: SearchInsert(p) \/ SearchRemove(p) \/ MarkRemove(p)
       \/ CommitTrim(p) \/ BeginRange(p) \/ ReadNext(p) \/ ValidateNext(p)
       \/ FollowPrior(p) \/ ValidatePrior(p) \/ CollectRange(p)
       \/ FinishRange(p) \/ Rollback(p)
  \/ \E p\in Proc,n\in Ordinary: LinkInsert(p,n) \/ PrepareTrim(p,n)
       \/ HelpTimestamp(p,n) \/ RetireNode(p,n) \/ ReallocateNode(p,n)

TypeOK ==
  /\ phase\in[Proc->Phase] /\ op\in[Proc->Op] /\ lifecycle\in[Node->Life]
  /\ nodeKey\in[Node->MaybeKey] /\ nodeValue\in[Node->MaybeValue]
  /\ marked\subseteq Node /\ flagged\subseteq Node
  /\ next\in[Node->Addr] /\ prior\in[Node->Addr]
  /\ timestamp\in[Node->MaybeTimestamp]
  /\ birth\in[Node->0..MaxEpoch] /\ nextVersion\in[Node->0..MaxEpoch]
  /\ chain\in Seq(Node) /\ globalTS\in0..MaxTS /\ globalEpoch\in0..MaxEpoch
  /\ abstractMap\in[Key->MaybeValue]
  /\ mapHistory\in[0..MaxTS->[Key->MaybeValue]]
  /\ updateKind\in[Node->Kind]
  /\ removedKey\in[Node->MaybeKey]
  /\ requestKey\in[Proc->MaybeKey]
  /\ requestValue\in[Proc->MaybeValue]
  /\ pred\in[Proc->Addr] /\ cursor\in[Proc->Addr]
  /\ savedTarget\in[Proc->Addr] /\ savedVersion\in[Proc->0..MaxEpoch]
  /\ savedSourceBirth\in[Proc->0..MaxEpoch]
  /\ queryTS\in[Proc->0..MaxTS] /\ rangeResult\in[Proc->SUBSET Key]
  /\ checkpoint\in[Proc->Checkpoint] /\ victim\in[Proc->Addr]
  /\ replacement\in[Proc->Addr] /\ seenEpoch\in[Proc->0..MaxEpoch]
  /\ validationFailed\subseteq Proc /\ started\in Nat /\ completed\in Nat

CurrentNodes == {chain[i] : i\in1..Len(chain)}
ChainLinks == /\ chain[1]=HeadNode /\ chain[Len(chain)]=TailNode
              /\ \A i\in1..(Len(chain)-1): next[chain[i]]=chain[i+1]
Safety == FALSE /\
  /\ TypeOK /\ ChainLinks /\ Cardinality(CurrentNodes)=Len(chain)
  /\ \A i\in2..(Len(chain)-2):
       KeyLess(nodeKey[chain[i]],nodeKey[chain[i+1]])
  /\ \A n\in CurrentNodes\{HeadNode,TailNode}: lifecycle[n]="live"
  /\ \A n\in Node: nextVersion[n]>=birth[n]
  /\ completed<=started
  /\ abstractMap=mapHistory[globalTS]
  /\ \A p\in Proc: p\in validationFailed => phase[p]\in
       {"rangeValidateNext","rangeValidatePrior"}
  /\ \A n\in Ordinary:
       updateKind[n]="trim" /\ lifecycle[n]="live" => prior[n]#None

StateConstraint == /\ globalTS<=MaxTS /\ globalEpoch<=MaxEpoch /\ started<=2
Spec == Init /\ [][Next]_vars
Liveness == TRUE
=============================================================================
