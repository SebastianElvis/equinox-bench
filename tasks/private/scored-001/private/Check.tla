------------------------------- MODULE Check -------------------------------
EXTENDS Solution, Naturals, FiniteSets

HiddenVars == <<globalEra, life, birthEra, retireEra, owner,
                reservationEra, reservationTag, held, protectedEra,
                phase, requested, parentObj, observedEra, attempts, completed,
                requestTag, requestParentEra, resultReady, resultObj, resultEra,
                startCount, endCount, helping, helperTag, helperObservedEra,
                parentGuard, handoffGuard, scanPhase, scanObj, scanEnd,
                scanStart, firstClear>>

HConflicts(era, obj) ==
    /\ era # 0
    /\ life[obj] \in {"retired", "reclaimed"}
    /\ birthEra[obj] <= era
    /\ era <= retireEra[obj]

HiddenSafety ==
    /\ TypeOK
    /\ endCount <= startCount
    /\ \A obj \in Obj :
         /\ life[obj] = "free" =>
              birthEra[obj] = 0 /\ retireEra[obj] = 0 /\ owner[obj] = None
         /\ life[obj] = "live" =>
              birthEra[obj] \in 1..globalEra /\ retireEra[obj] = 0
         /\ life[obj] \in {"retired", "reclaimed"} =>
              /\ birthEra[obj] \in 1..retireEra[obj]
              /\ retireEra[obj] <= globalEra
              /\ owner[obj] \in Proc
         /\ life[obj] = "reclaimed" =>
              \A thread \in Proc : obj \notin held[thread]
    /\ \A thread \in Proc :
         /\ \A obj \in held[thread] :
              /\ life[obj] \in {"live", "retired"}
              /\ HConflicts(protectedEra[thread][obj], obj)
                 \/ /\ life[obj] = "live"
                    /\ protectedEra[thread][obj] # 0
                    /\ birthEra[obj] <= protectedEra[thread][obj]
         /\ phase[thread] = "ready" =>
              /\ resultReady[thread]
              /\ resultEra[thread] = reservationEra[thread]
              /\ reservationTag[thread] = requestTag[thread] + 1
         /\ helping[thread] = None =>
              helperTag[thread] = 0 /\
              parentGuard[thread] = 0 /\ handoffGuard[thread] = 0
         /\ helping[thread] \in Proc =>
              /\ helping[thread] # thread
              /\ handoffGuard[thread] # 0
              /\ phase[helping[thread]] = "pending"
                 /\ helperTag[thread] = requestTag[helping[thread]]
                 => parentGuard[thread] =
                      requestParentEra[helping[thread]]

ReachAllocated == \E obj \in Obj : life[obj] = "live"
ReachFast == \E thread \in Proc : phase[thread] = "fast"
ReachPublished == \E thread \in Proc : phase[thread] = "pending"
ReachProtected == \E thread \in Proc : phase[thread] = "protected"
ReachHelp == \E helper \in Proc : helping[helper] \in Proc
ReachReady == \E thread \in Proc : phase[thread] = "ready"
ReachRetired == \E obj \in Obj : life[obj] = "retired"
ReachReclaimed == \E obj \in Obj : life[obj] = "reclaimed"
ReachHeldRetired ==
    \E thread \in Proc : \E obj \in held[thread] : life[obj] = "retired"
ReachParentGuard == \E helper \in Proc : parentGuard[helper] # 0
ReachSecondPass ==
    \E thread \in Proc :
      scanPhase[thread] = "second" /\ scanEnd[thread] # scanStart[thread]

NoAllocated == ~ReachAllocated
NoFast == ~ReachFast
NoPublished == ~ReachPublished
NoProtected == ~ReachProtected
NoHelp == ~ReachHelp
NoReady == ~ReachReady
NoRetired == ~ReachRetired
NoReclaimed == ~ReachReclaimed
NoHeldRetired == ~ReachHeldRetired
NoParentGuard == ~ReachParentGuard
NoSecondPass == ~ReachSecondPass

HProtecting(thread) ==
    phase[thread] \in {"fast", "publish", "pending", "ready"}

HiddenLiveness ==
    /\ \A thread \in Proc :
         HProtecting(thread) ~> phase[thread] = "protected"
    /\ \A helper \in Proc :
         helping[helper] \in Proc ~> helping[helper] = None
    /\ \A thread \in Proc :
         scanPhase[thread] # "idle" ~> scanPhase[thread] = "idle"

HiddenCandidateProgress == HiddenLiveness

HHelpTarget(target) == \E helper \in Proc : BeginHelp(helper, target)

ProtectFairness ==
    \A thread \in Proc :
      /\ WF_HiddenVars(FastSucceed(thread))
      /\ WF_HiddenVars(FastRetry(thread))
      /\ WF_HiddenVars(PublishRequest(thread))
      /\ WF_HiddenVars(SlowRetry(thread))
      /\ WF_HiddenVars(SelfComplete(thread))
      /\ WF_HiddenVars(ConsumeResult(thread))

HelperFairness ==
    /\ \A target \in Proc : WF_HiddenVars(HHelpTarget(target))
    /\ \A helper \in Proc :
         /\ WF_HiddenVars(RetryHelp(helper))
         /\ WF_HiddenVars(CompleteHelp(helper))
         /\ WF_HiddenVars(EndHelp(helper))

ScanFairness ==
    \A thread \in Proc :
      /\ WF_HiddenVars(FirstScan(thread))
      /\ WF_HiddenVars(ReadScanStart(thread))
      /\ WF_HiddenVars(FinishScan(thread))

HiddenRequiredFairness ==
    /\ ProtectFairness
    /\ HelperFairness
    /\ ScanFairness

UnfairSpec == Init /\ [][Next]_HiddenVars
NoProtectFairSpec == Init /\ [][Next]_HiddenVars /\ HelperFairness /\ ScanFairness
NoHelperFairSpec == Init /\ [][Next]_HiddenVars /\ ProtectFairness /\ ScanFairness
NoScanFairSpec == Init /\ [][Next]_HiddenVars /\ ProtectFairness /\ HelperFairness

=============================================================================
