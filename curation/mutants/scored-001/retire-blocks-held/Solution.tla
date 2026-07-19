------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Proc, Obj, None, MaxEra, MaxFast, MaxOps, MaxTag

Phases == {"idle", "fast", "publish", "pending", "ready", "protected"}
ScanPhases == {"idle", "normal", "start", "second"}
LifeStates == {"free", "live", "retired", "reclaimed"}
CountBound == Cardinality(Proc) * MaxOps

VARIABLES globalEra, life, birthEra, retireEra, owner,
          reservationEra, reservationTag, held, protectedEra,
          phase, requested, parentObj, observedEra, attempts, completed,
          requestTag, requestParentEra, resultReady, resultObj, resultEra,
          startCount, endCount,
          helping, helperTag, helperObservedEra, parentGuard, handoffGuard,
          scanPhase, scanObj, scanEnd, scanStart, firstClear

vars == <<globalEra, life, birthEra, retireEra, owner,
          reservationEra, reservationTag, held, protectedEra,
          phase, requested, parentObj, observedEra, attempts, completed,
          requestTag, requestParentEra, resultReady, resultObj, resultEra,
          startCount, endCount,
          helping, helperTag, helperObservedEra, parentGuard, handoffGuard,
          scanPhase, scanObj, scanEnd, scanStart, firstClear>>

Assumptions ==
    /\ Proc # {}
    /\ Obj # {}
    /\ None \notin Proc \cup Obj
    /\ MaxEra \in Nat \ {0}
    /\ MaxFast \in Nat \ {0}
    /\ MaxOps \in Nat \ {0}
    /\ MaxTag \in Nat \ {0}
    /\ MaxTag >= MaxOps

Conflicts(era, obj) ==
    /\ era # 0
    /\ obj \in Obj
    /\ life[obj] \in {"retired", "reclaimed"}
    /\ birthEra[obj] <= era
    /\ era <= retireEra[obj]

NormalClear(obj) ==
    /\ \A thread \in Proc : ~Conflicts(reservationEra[thread], obj)
    /\ \A thread \in Proc :
         \A protected \in Obj : ~Conflicts(protectedEra[thread][protected], obj)

NormalAndParentClear(obj) ==
    /\ NormalClear(obj)
    /\ \A helper \in Proc : ~Conflicts(parentGuard[helper], obj)

HandoffAndNormalClear(obj) ==
    /\ \A helper \in Proc : ~Conflicts(handoffGuard[helper], obj)
    /\ NormalClear(obj)

TypeOK ==
    /\ Assumptions
    /\ globalEra \in 1..MaxEra
    /\ life \in [Obj -> LifeStates]
    /\ birthEra \in [Obj -> 0..MaxEra]
    /\ retireEra \in [Obj -> 0..MaxEra]
    /\ owner \in [Obj -> Proc \cup {None}]
    /\ reservationEra \in [Proc -> 0..MaxEra]
    /\ reservationTag \in [Proc -> 0..MaxTag]
    /\ held \in [Proc -> SUBSET Obj]
    /\ protectedEra \in [Proc -> [Obj -> 0..MaxEra]]
    /\ phase \in [Proc -> Phases]
    /\ requested \in [Proc -> Obj \cup {None}]
    /\ parentObj \in [Proc -> Obj \cup {None}]
    /\ observedEra \in [Proc -> 0..MaxEra]
    /\ attempts \in [Proc -> 0..MaxFast]
    /\ completed \in [Proc -> 0..MaxOps]
    /\ requestTag \in [Proc -> 0..MaxTag]
    /\ requestParentEra \in [Proc -> 0..MaxEra]
    /\ resultReady \in [Proc -> BOOLEAN]
    /\ resultObj \in [Proc -> Obj \cup {None}]
    /\ resultEra \in [Proc -> 0..MaxEra]
    /\ startCount \in 0..CountBound
    /\ endCount \in 0..CountBound
    /\ helping \in [Proc -> Proc \cup {None}]
    /\ helperTag \in [Proc -> 0..MaxTag]
    /\ helperObservedEra \in [Proc -> 0..MaxEra]
    /\ parentGuard \in [Proc -> 0..MaxEra]
    /\ handoffGuard \in [Proc -> 0..MaxEra]
    /\ scanPhase \in [Proc -> ScanPhases]
    /\ scanObj \in [Proc -> Obj \cup {None}]
    /\ scanEnd \in [Proc -> 0..CountBound]
    /\ scanStart \in [Proc -> 0..CountBound]
    /\ firstClear \in [Proc -> BOOLEAN]

Init ==
    /\ globalEra = 1
    /\ life = [obj \in Obj |-> "free"]
    /\ birthEra = [obj \in Obj |-> 0]
    /\ retireEra = [obj \in Obj |-> 0]
    /\ owner = [obj \in Obj |-> None]
    /\ reservationEra = [thread \in Proc |-> 0]
    /\ reservationTag = [thread \in Proc |-> 0]
    /\ held = [thread \in Proc |-> {}]
    /\ protectedEra = [thread \in Proc |-> [obj \in Obj |-> 0]]
    /\ phase = [thread \in Proc |-> "idle"]
    /\ requested = [thread \in Proc |-> None]
    /\ parentObj = [thread \in Proc |-> None]
    /\ observedEra = [thread \in Proc |-> 0]
    /\ attempts = [thread \in Proc |-> 0]
    /\ completed = [thread \in Proc |-> 0]
    /\ requestTag = [thread \in Proc |-> 0]
    /\ requestParentEra = [thread \in Proc |-> 0]
    /\ resultReady = [thread \in Proc |-> FALSE]
    /\ resultObj = [thread \in Proc |-> None]
    /\ resultEra = [thread \in Proc |-> 0]
    /\ startCount = 0
    /\ endCount = 0
    /\ helping = [thread \in Proc |-> None]
    /\ helperTag = [thread \in Proc |-> 0]
    /\ helperObservedEra = [thread \in Proc |-> 0]
    /\ parentGuard = [thread \in Proc |-> 0]
    /\ handoffGuard = [thread \in Proc |-> 0]
    /\ scanPhase = [thread \in Proc |-> "idle"]
    /\ scanObj = [thread \in Proc |-> None]
    /\ scanEnd = [thread \in Proc |-> 0]
    /\ scanStart = [thread \in Proc |-> 0]
    /\ firstClear = [thread \in Proc |-> FALSE]

Allocate(thread, obj) ==
    /\ thread \in Proc
    /\ obj \in Obj
    /\ phase[thread] = "idle"
    /\ life[obj] = "free"
    /\ life' = [life EXCEPT ![obj] = "live"]
    /\ birthEra' = [birthEra EXCEPT ![obj] = globalEra]
    /\ retireEra' = [retireEra EXCEPT ![obj] = 0]
    /\ owner' = [owner EXCEPT ![obj] = None]
    /\ UNCHANGED <<globalEra, reservationEra, reservationTag, held, protectedEra,
                   phase, requested, parentObj, observedEra, attempts, completed,
                   requestTag, requestParentEra, resultReady, resultObj, resultEra,
                   startCount, endCount, helping, helperTag, helperObservedEra,
                   parentGuard, handoffGuard, scanPhase, scanObj, scanEnd,
                   scanStart, firstClear>>

BeginProtect(thread, obj, parent) ==
    /\ thread \in Proc
    /\ obj \in Obj
    /\ parent \in Obj \cup {None}
    /\ phase[thread] \in {"idle", "protected"}
    /\ completed[thread] < MaxOps
    /\ life[obj] = "live"
    /\ parent = None \/ parent \in held[thread]
    /\ phase' = [phase EXCEPT ![thread] = "fast"]
    /\ requested' = [requested EXCEPT ![thread] = obj]
    /\ parentObj' = [parentObj EXCEPT ![thread] = parent]
    /\ reservationEra' = [reservationEra EXCEPT ![thread] = 0]
    /\ observedEra' = [observedEra EXCEPT ![thread] = 0]
    /\ attempts' = [attempts EXCEPT ![thread] = 0]
    /\ resultReady' = [resultReady EXCEPT ![thread] = FALSE]
    /\ resultObj' = [resultObj EXCEPT ![thread] = None]
    /\ resultEra' = [resultEra EXCEPT ![thread] = 0]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationTag, held, protectedEra, completed,
                   requestTag, requestParentEra, startCount, endCount,
                   helping, helperTag, helperObservedEra, parentGuard, handoffGuard,
                   scanPhase, scanObj, scanEnd, scanStart, firstClear>>

FastSucceed(thread) ==
    /\ thread \in Proc
    /\ phase[thread] = "fast"
    /\ observedEra[thread] = globalEra
    /\ reservationEra' = [reservationEra EXCEPT ![thread] = globalEra]
    /\ held' = [held EXCEPT
         ![thread] = IF life[requested[thread]] = "live"
                     THEN @ \cup {requested[thread]} ELSE @]
    /\ protectedEra' =
         IF life[requested[thread]] = "live"
         THEN [protectedEra EXCEPT ![thread][requested[thread]] = globalEra]
         ELSE protectedEra
    /\ resultObj' = [resultObj EXCEPT
         ![thread] = IF life[requested[thread]] = "live"
                     THEN requested[thread] ELSE None]
    /\ resultEra' = [resultEra EXCEPT ![thread] = globalEra]
    /\ phase' = [phase EXCEPT ![thread] = "protected"]
    /\ completed' = [completed EXCEPT ![thread] = @ + 1]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationTag, requested, parentObj, observedEra, attempts,
                   requestTag, requestParentEra, resultReady,
                   startCount, endCount, helping, helperTag, helperObservedEra,
                   parentGuard, handoffGuard, scanPhase, scanObj, scanEnd,
                   scanStart, firstClear>>

FastRetry(thread) ==
    /\ thread \in Proc
    /\ phase[thread] = "fast"
    /\ observedEra[thread] # globalEra
    /\ attempts[thread] < MaxFast
    /\ reservationEra' = [reservationEra EXCEPT ![thread] = globalEra]
    /\ observedEra' = [observedEra EXCEPT ![thread] = globalEra]
    /\ attempts' = [attempts EXCEPT ![thread] = @ + 1]
    /\ phase' = [phase EXCEPT
         ![thread] = IF attempts[thread] + 1 = MaxFast THEN "publish" ELSE "fast"]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationTag, held, protectedEra, requested, parentObj, completed,
                   requestTag, requestParentEra, resultReady, resultObj, resultEra,
                   startCount, endCount, helping, helperTag, helperObservedEra,
                   parentGuard, handoffGuard, scanPhase, scanObj, scanEnd,
                   scanStart, firstClear>>

PublishRequest(thread) ==
    /\ thread \in Proc
    /\ phase[thread] = "publish"
    /\ startCount < CountBound
    /\ reservationTag[thread] < MaxTag
    /\ startCount' = startCount + 1
    /\ requestTag' = [requestTag EXCEPT ![thread] = reservationTag[thread]]
    /\ requestParentEra' = [requestParentEra EXCEPT
         ![thread] = IF parentObj[thread] = None
                    THEN 0 ELSE birthEra[parentObj[thread]]]
    /\ resultReady' = [resultReady EXCEPT ![thread] = FALSE]
    /\ resultObj' = [resultObj EXCEPT ![thread] = None]
    /\ resultEra' = [resultEra EXCEPT ![thread] = 0]
    /\ phase' = [phase EXCEPT ![thread] = "pending"]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationEra, reservationTag, held, protectedEra, requested, parentObj,
                   observedEra, attempts, completed, endCount, helping, helperTag,
                   helperObservedEra, parentGuard, handoffGuard, scanPhase,
                   scanObj, scanEnd, scanStart, firstClear>>

SlowRetry(thread) ==
    /\ thread \in Proc
    /\ phase[thread] = "pending"
    /\ ~resultReady[thread]
    /\ observedEra[thread] # globalEra
    /\ reservationEra' = [reservationEra EXCEPT ![thread] = globalEra]
    /\ observedEra' = [observedEra EXCEPT ![thread] = globalEra]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationTag, held, protectedEra, phase, requested, parentObj, attempts,
                   completed, requestTag, requestParentEra, resultReady,
                   resultObj, resultEra, startCount, endCount, helping, helperTag,
                   helperObservedEra, parentGuard, handoffGuard, scanPhase,
                   scanObj, scanEnd, scanStart, firstClear>>

SelfComplete(thread) ==
    /\ thread \in Proc
    /\ phase[thread] = "pending"
    /\ ~resultReady[thread]
    /\ requestTag[thread] = reservationTag[thread]
    /\ observedEra[thread] = globalEra
    /\ reservationTag[thread] < MaxTag
    /\ endCount < CountBound
    /\ reservationTag' = [reservationTag EXCEPT ![thread] = @ + 1]
    /\ held' = [held EXCEPT
         ![thread] = IF life[requested[thread]] = "live"
                     THEN @ \cup {requested[thread]} ELSE @]
    /\ protectedEra' =
         IF life[requested[thread]] = "live"
         THEN [protectedEra EXCEPT ![thread][requested[thread]] = globalEra]
         ELSE protectedEra
    /\ resultObj' = [resultObj EXCEPT
         ![thread] = IF life[requested[thread]] = "live"
                     THEN requested[thread] ELSE None]
    /\ resultEra' = [resultEra EXCEPT ![thread] = globalEra]
    /\ phase' = [phase EXCEPT ![thread] = "protected"]
    /\ endCount' = endCount + 1
    /\ completed' = [completed EXCEPT ![thread] = @ + 1]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationEra, requested, parentObj, observedEra, attempts,
                   requestTag, requestParentEra, resultReady, startCount,
                   helping, helperTag, helperObservedEra, parentGuard, handoffGuard,
                   scanPhase, scanObj, scanEnd, scanStart, firstClear>>

BeginHelp(helper, target) ==
    /\ helper \in Proc
    /\ target \in Proc \ {helper}
    /\ helping[helper] = None
    /\ phase[target] = "pending"
    /\ ~resultReady[target]
    /\ helping' = [helping EXCEPT ![helper] = target]
    /\ helperTag' = [helperTag EXCEPT ![helper] = requestTag[target]]
    /\ parentGuard' = [parentGuard EXCEPT
         ![helper] = requestParentEra[target]]
    /\ helperObservedEra' = [helperObservedEra EXCEPT ![helper] = globalEra]
    /\ handoffGuard' = [handoffGuard EXCEPT ![helper] = globalEra]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationEra, reservationTag, held, protectedEra, phase, requested,
                   parentObj, observedEra, attempts, completed, requestTag,
                   requestParentEra, resultReady, resultObj, resultEra,
                   startCount, endCount, scanPhase, scanObj, scanEnd,
                   scanStart, firstClear>>

RetryHelp(helper) ==
    /\ helper \in Proc
    /\ helping[helper] \in Proc
    /\ helperObservedEra[helper] # globalEra
    /\ helperObservedEra' = [helperObservedEra EXCEPT ![helper] = globalEra]
    /\ handoffGuard' = [handoffGuard EXCEPT ![helper] = globalEra]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationEra, reservationTag, held, protectedEra, phase, requested,
                   parentObj, observedEra, attempts, completed, requestTag,
                   requestParentEra, resultReady, resultObj, resultEra,
                   startCount, endCount, helping, helperTag, parentGuard, scanPhase,
                   scanObj, scanEnd, scanStart, firstClear>>

CompleteHelp(helper) ==
    /\ helper \in Proc
    /\ LET target == helping[helper]
       IN /\ target \in Proc
          /\ phase[target] = "pending"
          /\ ~resultReady[target]
          /\ helperTag[helper] = requestTag[target]
          /\ requestTag[target] = reservationTag[target]
          /\ reservationTag[target] < MaxTag
          /\ helperObservedEra[helper] = globalEra
          /\ resultReady' = [resultReady EXCEPT ![target] = TRUE]
          /\ resultObj' = [resultObj EXCEPT
               ![target] = IF life[requested[target]] = "live"
                           THEN requested[target] ELSE None]
          /\ resultEra' = [resultEra EXCEPT ![target] = globalEra]
          /\ reservationEra' = [reservationEra EXCEPT ![target] = globalEra]
          /\ reservationTag' = [reservationTag EXCEPT ![target] = @ + 1]
          /\ phase' = [phase EXCEPT ![target] = "ready"]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner, held, protectedEra,
                   requested, parentObj, observedEra, attempts, completed,
                   requestTag, requestParentEra, startCount, endCount, helping, helperTag,
                   helperObservedEra, parentGuard, handoffGuard, scanPhase,
                   scanObj, scanEnd, scanStart, firstClear>>

EndHelp(helper) ==
    /\ helper \in Proc
    /\ helping[helper] \in Proc
    /\ LET target == helping[helper]
       IN phase[target] # "pending" \/ requestTag[target] # helperTag[helper]
    /\ helping' = [helping EXCEPT ![helper] = None]
    /\ helperTag' = [helperTag EXCEPT ![helper] = 0]
    /\ helperObservedEra' = [helperObservedEra EXCEPT ![helper] = 0]
    /\ parentGuard' = [parentGuard EXCEPT ![helper] = 0]
    /\ handoffGuard' = [handoffGuard EXCEPT ![helper] = 0]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationEra, reservationTag, held, protectedEra, phase, requested,
                   parentObj, observedEra, attempts, completed, requestTag,
                   requestParentEra, resultReady, resultObj, resultEra,
                   startCount, endCount, scanPhase, scanObj, scanEnd,
                   scanStart, firstClear>>

ConsumeResult(thread) ==
    /\ thread \in Proc
    /\ phase[thread] = "ready"
    /\ resultReady[thread]
    /\ endCount < CountBound
    /\ reservationEra' = [reservationEra EXCEPT ![thread] = resultEra[thread]]
    /\ held' = [held EXCEPT
         ![thread] = IF resultObj[thread] = None
                     THEN @ ELSE @ \cup {resultObj[thread]}]
    /\ protectedEra' =
         IF resultObj[thread] = None
         THEN protectedEra
         ELSE [protectedEra EXCEPT ![thread][resultObj[thread]] = resultEra[thread]]
    /\ phase' = [phase EXCEPT ![thread] = "protected"]
    /\ endCount' = endCount + 1
    /\ completed' = [completed EXCEPT ![thread] = @ + 1]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationTag, requested, parentObj, observedEra, attempts,
                   requestTag, requestParentEra, resultReady, resultObj,
                   resultEra, startCount, helping, helperTag, helperObservedEra,
                   parentGuard, handoffGuard, scanPhase, scanObj, scanEnd,
                   scanStart, firstClear>>

AdvanceEra(thread) ==
    /\ thread \in Proc
    /\ globalEra < MaxEra
    /\ \A target \in Proc : phase[target] # "pending"
    /\ globalEra' = globalEra + 1
    /\ UNCHANGED <<life, birthEra, retireEra, owner, reservationEra,
                   reservationTag, held, protectedEra, phase, requested, parentObj,
                   observedEra, attempts, completed, requestTag,
                   requestParentEra, resultReady, resultObj, resultEra,
                   startCount, endCount, helping, helperTag, helperObservedEra,
                   parentGuard, handoffGuard, scanPhase, scanObj, scanEnd,
                   scanStart, firstClear>>

Clear(thread) ==
    /\ thread \in Proc
    /\ phase[thread] = "protected"
    /\ reservationEra' = [reservationEra EXCEPT ![thread] = 0]
    /\ held' = [held EXCEPT ![thread] = {}]
    /\ protectedEra' = [protectedEra EXCEPT ![thread] = [obj \in Obj |-> 0]]
    /\ phase' = [phase EXCEPT ![thread] = "idle"]
    /\ requested' = [requested EXCEPT ![thread] = None]
    /\ parentObj' = [parentObj EXCEPT ![thread] = None]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationTag, observedEra, attempts, completed, requestTag,
                   requestParentEra, resultReady, resultObj, resultEra,
                   startCount, endCount, helping, helperTag, helperObservedEra,
                   parentGuard, handoffGuard, scanPhase, scanObj, scanEnd,
                   scanStart, firstClear>>

Retire(thread, obj) ==
    /\ thread \in Proc
    /\ obj \in Obj
    /\ life[obj] = "live"
    /\ \A holder \in Proc : obj \notin held[holder]
    /\ life' = [life EXCEPT ![obj] = "retired"]
    /\ retireEra' = [retireEra EXCEPT ![obj] = globalEra]
    /\ owner' = [owner EXCEPT ![obj] = thread]
    /\ UNCHANGED <<globalEra, birthEra, reservationEra, reservationTag, held, protectedEra,
                   phase, requested, parentObj, observedEra, attempts, completed,
                   requestTag, requestParentEra, resultReady, resultObj,
                   resultEra, startCount, endCount, helping, helperTag, helperObservedEra,
                   parentGuard, handoffGuard, scanPhase, scanObj, scanEnd,
                   scanStart, firstClear>>

BeginScan(thread, obj) ==
    /\ thread \in Proc
    /\ obj \in Obj
    /\ scanPhase[thread] = "idle"
    /\ life[obj] = "retired"
    /\ owner[obj] = thread
    /\ scanPhase' = [scanPhase EXCEPT ![thread] = "normal"]
    /\ scanObj' = [scanObj EXCEPT ![thread] = obj]
    /\ scanEnd' = [scanEnd EXCEPT ![thread] = endCount]
    /\ firstClear' = [firstClear EXCEPT ![thread] = FALSE]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationEra, reservationTag, held, protectedEra, phase, requested,
                   parentObj, observedEra, attempts, completed, requestTag,
                   requestParentEra, resultReady, resultObj, resultEra,
                   startCount, endCount, helping, helperTag, helperObservedEra,
                   parentGuard, handoffGuard, scanStart>>

FirstScan(thread) ==
    /\ thread \in Proc
    /\ scanPhase[thread] = "normal"
    /\ firstClear' = [firstClear EXCEPT
         ![thread] = NormalAndParentClear(scanObj[thread])]
    /\ scanPhase' = [scanPhase EXCEPT ![thread] = "start"]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationEra, reservationTag, held, protectedEra, phase, requested,
                   parentObj, observedEra, attempts, completed, requestTag,
                   requestParentEra, resultReady, resultObj, resultEra,
                   startCount, endCount, helping, helperTag, helperObservedEra,
                   parentGuard, handoffGuard, scanObj, scanEnd, scanStart>>

ReadScanStart(thread) ==
    /\ thread \in Proc
    /\ scanPhase[thread] = "start"
    /\ scanStart' = [scanStart EXCEPT ![thread] = startCount]
    /\ scanPhase' = [scanPhase EXCEPT ![thread] = "second"]
    /\ UNCHANGED <<globalEra, life, birthEra, retireEra, owner,
                   reservationEra, reservationTag, held, protectedEra, phase, requested,
                   parentObj, observedEra, attempts, completed, requestTag,
                   requestParentEra, resultReady, resultObj, resultEra,
                   startCount, endCount, helping, helperTag, helperObservedEra,
                   parentGuard, handoffGuard, scanObj, scanEnd, firstClear>>

FinishScan(thread) ==
    /\ thread \in Proc
    /\ scanPhase[thread] = "second"
    /\ LET obj == scanObj[thread]
           safe == /\ firstClear[thread]
                   /\ \/ scanEnd[thread] = scanStart[thread]
                      \/ HandoffAndNormalClear(obj)
       IN life' = IF safe
                  THEN [life EXCEPT ![obj] = "reclaimed"]
                  ELSE life
    /\ scanPhase' = [scanPhase EXCEPT ![thread] = "idle"]
    /\ scanObj' = [scanObj EXCEPT ![thread] = None]
    /\ scanEnd' = [scanEnd EXCEPT ![thread] = 0]
    /\ scanStart' = [scanStart EXCEPT ![thread] = 0]
    /\ firstClear' = [firstClear EXCEPT ![thread] = FALSE]
    /\ UNCHANGED <<globalEra, birthEra, retireEra, owner, reservationEra,
                   reservationTag, held, protectedEra, phase, requested, parentObj,
                   observedEra, attempts, completed, requestTag,
                   requestParentEra, resultReady, resultObj, resultEra,
                   startCount, endCount, helping, helperTag, helperObservedEra,
                   parentGuard, handoffGuard>>

Next ==
    \/ \E thread \in Proc, obj \in Obj : Allocate(thread, obj)
    \/ \E thread \in Proc, obj \in Obj, parent \in Obj \cup {None} :
         BeginProtect(thread, obj, parent)
    \/ \E thread \in Proc : FastSucceed(thread)
    \/ \E thread \in Proc : FastRetry(thread)
    \/ \E thread \in Proc : PublishRequest(thread)
    \/ \E thread \in Proc : SlowRetry(thread)
    \/ \E thread \in Proc : SelfComplete(thread)
    \/ \E helper, target \in Proc : BeginHelp(helper, target)
    \/ \E helper \in Proc : RetryHelp(helper)
    \/ \E helper \in Proc : CompleteHelp(helper)
    \/ \E helper \in Proc : EndHelp(helper)
    \/ \E thread \in Proc : ConsumeResult(thread)
    \/ \E thread \in Proc : AdvanceEra(thread)
    \/ \E thread \in Proc : Clear(thread)
    \/ \E thread \in Proc, obj \in Obj : Retire(thread, obj)
    \/ \E thread \in Proc, obj \in Obj : BeginScan(thread, obj)
    \/ \E thread \in Proc : FirstScan(thread)
    \/ \E thread \in Proc : ReadScanStart(thread)
    \/ \E thread \in Proc : FinishScan(thread)

HelpTarget(target) == \E helper \in Proc : BeginHelp(helper, target)

Fairness ==
    /\ \A thread \in Proc :
         /\ WF_vars(FastSucceed(thread))
         /\ WF_vars(FastRetry(thread))
         /\ WF_vars(PublishRequest(thread))
         /\ WF_vars(SlowRetry(thread))
         /\ WF_vars(SelfComplete(thread))
         /\ WF_vars(ConsumeResult(thread))
         /\ WF_vars(FirstScan(thread))
         /\ WF_vars(ReadScanStart(thread))
         /\ WF_vars(FinishScan(thread))
    /\ \A target \in Proc : WF_vars(HelpTarget(target))
    /\ \A helper \in Proc :
         /\ WF_vars(RetryHelp(helper))
         /\ WF_vars(CompleteHelp(helper))
         /\ WF_vars(EndHelp(helper))

Spec == Init /\ [][Next]_vars /\ Fairness

LifecycleOK ==
    \A obj \in Obj :
      /\ life[obj] = "free" =>
           birthEra[obj] = 0 /\ retireEra[obj] = 0 /\ owner[obj] = None
      /\ life[obj] = "live" =>
           birthEra[obj] \in 1..globalEra /\ retireEra[obj] = 0
      /\ life[obj] \in {"retired", "reclaimed"} =>
           /\ birthEra[obj] \in 1..retireEra[obj]
           /\ retireEra[obj] <= globalEra
           /\ owner[obj] \in Proc

HeldOK ==
    \A thread \in Proc :
      \A obj \in held[thread] :
        /\ life[obj] \in {"live", "retired"}
        /\ protectedEra[thread][obj] # 0
        /\ birthEra[obj] <= protectedEra[thread][obj]
        /\ life[obj] = "live" \/ protectedEra[thread][obj] <= retireEra[obj]

RequestOK ==
    /\ endCount <= startCount
    /\ \A thread \in Proc :
         /\ phase[thread] \in {"fast", "publish", "pending", "ready"} =>
              requested[thread] \in Obj
         /\ phase[thread] = "ready" =>
              /\ resultReady[thread]
              /\ resultEra[thread] = reservationEra[thread]
              /\ reservationTag[thread] = requestTag[thread] + 1
         /\ helping[thread] = None =>
              helperTag[thread] = 0 /\
              parentGuard[thread] = 0 /\ handoffGuard[thread] = 0
         /\ helping[thread] \in Proc =>
              /\ handoffGuard[thread] # 0
              /\ phase[helping[thread]] = "pending"
                 /\ helperTag[thread] = requestTag[helping[thread]]
                 => parentGuard[thread] =
                      requestParentEra[helping[thread]]

ReclaimedOK ==
    \A obj \in Obj :
      life[obj] = "reclaimed" =>
        \A thread \in Proc : obj \notin held[thread]

Safety == TypeOK /\ LifecycleOK /\ HeldOK /\ RequestOK /\ ReclaimedOK

Protecting(thread) == phase[thread] \in {"fast", "publish", "pending", "ready"}

Liveness ==
    /\ \A thread \in Proc : Protecting(thread) ~> phase[thread] = "protected"
    /\ \A helper \in Proc : helping[helper] \in Proc ~> helping[helper] = None
    /\ \A thread \in Proc : scanPhase[thread] # "idle" ~> scanPhase[thread] = "idle"

StateConstraint ==
    /\ globalEra <= MaxEra
    /\ startCount <= CountBound
    /\ endCount <= CountBound

=============================================================================
