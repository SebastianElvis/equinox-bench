-------------------------------- MODULE Check ---------------------------------
EXTENDS Solution

Obs == <<phase, queue, tail, pred, succ, owner, repairing,
         prevFixed, nextFixed, budget, grant, outcome,
         attempts, acquisitions, timeouts, entered, cancelled>>

Occurrences(s, p) ==
    Cardinality({i \in 1..Len(s) : s[i] = p})

HiddenInSeq(s, p) == \E i \in 1..Len(s) : s[i] = p
HiddenPosition(s, p) == CHOOSE i \in 1..Len(s) : s[i] = p

HiddenQueueDiscipline ==
    /\ \A i, j \in 1..Len(queue) : i # j => queue[i] # queue[j]
    /\ \A p \in Proc :
         HiddenInSeq(queue, p) <=>
           phase[p] \in {"queued", "timeoutRepair", "granted",
                         "critical", "releasing"}
    /\ (Len(queue) = 0) <=> (tail = None)
    /\ Len(queue) > 0 => tail = queue[Len(queue)]

HiddenOwnerAndGrant ==
    /\ owner = None \/
         /\ Len(queue) > 0
         /\ queue[1] = owner
         /\ phase[owner] \in {"critical", "releasing"}
    /\ \A p \in Proc :
         phase[p] \in {"critical", "releasing"} <=> owner = p
    /\ Cardinality({p \in Proc : grant[p]}) <= 1
    /\ \A p \in Proc : grant[p] <=> phase[p] = "granted"
    /\ \A p \in Proc :
         phase[p] = "granted" =>
           /\ owner = None
           /\ Len(queue) > 0
           /\ queue[1] = p

HiddenLinkDiscipline ==
    /\ repairing = None =>
         \A p \in Proc :
           IF HiddenInSeq(queue, p)
           THEN LET i == HiddenPosition(queue, p) IN
                /\ pred[p] = IF i = 1 THEN None ELSE queue[i - 1]
                /\ succ[p] =
                     IF i = Len(queue) THEN None ELSE queue[i + 1]
           ELSE /\ pred[p] = None
                /\ succ[p] = None
    /\ repairing # None =>
         /\ repairing \in Proc
         /\ phase[repairing] = "timeoutRepair"
         /\ HiddenInSeq(queue, repairing)
         /\ pred[repairing] \in Proc
         /\ LET r == repairing IN
            /\ prevFixed[r] => succ[pred[r]] = succ[r]
            /\ ~prevFixed[r] => succ[pred[r]] = r
            /\ nextFixed[r] =>
                 (succ[r] = None \/ pred[succ[r]] = pred[r])
            /\ ~nextFixed[r] =>
                 /\ succ[r] \in Proc
                 /\ pred[succ[r]] = r

HiddenAttemptAccounting ==
    \A p \in Proc :
      /\ acquisitions[p] + timeouts[p] <= attempts[p]
      /\ attempts[p] =
           acquisitions[p] + timeouts[p] +
             IF phase[p] \in {"queued", "timeoutRepair", "granted"}
             THEN 1 ELSE 0
      /\ (outcome[p] = "none") <=>
           (attempts[p] > acquisitions[p] + timeouts[p] \/
             attempts[p] = 0)
      /\ phase[p] = "detached" => outcome[p] = "timeout"
      /\ phase[p] \in {"critical", "releasing", "done"} =>
           outcome[p] = "acquired"

HiddenLogAccounting ==
    /\ \A p \in Proc :
         /\ Occurrences(entered, p) = acquisitions[p]
         /\ Occurrences(cancelled, p) = timeouts[p]
         /\ ~(HiddenInSeq(entered, p) /\ HiddenInSeq(cancelled, p))
    /\ Len(entered) =
         Cardinality({p \in Proc : acquisitions[p] = 1})
    /\ Len(cancelled) =
         Cardinality({p \in Proc : timeouts[p] = 1})

HiddenRepairDiscipline ==
    /\ repairing = None <=>
         ~(\E p \in Proc : phase[p] = "timeoutRepair")
    /\ \A p \in Proc :
         /\ phase[p] = "timeoutRepair" => repairing = p
         /\ repairing # p =>
              /\ ~prevFixed[p]
              /\ ~nextFixed[p]
         /\ phase[p] \in {"timeoutRepair", "detached"} => budget[p] = 0

HiddenOutcomeDiscipline ==
    \A p \in Proc :
      /\ outcome[p] = "acquired" => acquisitions[p] > 0
      /\ outcome[p] = "timeout" => timeouts[p] > 0
      /\ phase[p] = "outside" =>
           attempts[p] = acquisitions[p] + timeouts[p]
      /\ phase[p] = "queued" => ~grant[p]

HiddenSafety ==
    /\ TypeOK
    /\ HiddenQueueDiscipline
    /\ HiddenOwnerAndGrant
    /\ HiddenLinkDiscipline
    /\ HiddenAttemptAccounting
    /\ HiddenLogAccounting
    /\ HiddenRepairDiscipline
    /\ HiddenOutcomeDiscipline

HiddenLiveness ==
    \A p \in Proc :
      /\ (attempts[p] > acquisitions[p] + timeouts[p]) ~>
           (attempts[p] = acquisitions[p] + timeouts[p])
      /\ (phase[p] \in {"critical", "releasing", "done", "detached"}) ~>
           (phase[p] = "outside")

TwoQueuedExists ==
    Len(queue) >= 2

TickedExists ==
    \E p \in Proc : phase[p] = "queued" /\ budget[p] < MaxDelay

GrantExists ==
    \E p \in Proc : phase[p] = "granted" /\ grant[p]

CriticalExists ==
    owner # None

InteriorRepairExists ==
    \E p \in Proc :
      /\ repairing = p
      /\ pred[p] \in Proc
      /\ succ[p] \in Proc

PrevOnlyExists ==
    \E p \in Proc :
      /\ repairing = p
      /\ prevFixed[p]
      /\ ~nextFixed[p]

NextOnlyExists ==
    \E p \in Proc :
      /\ repairing = p
      /\ ~prevFixed[p]
      /\ nextFixed[p]

TimeoutExists ==
    Len(cancelled) > 0

HandoffExists ==
    \E p \in Proc :
      /\ phase[p] = "granted"
      /\ Len(entered) > 0

ReleaseExists ==
    \E p \in Proc : phase[p] = "done"

NoTwoQueued == ~TwoQueuedExists
NoTicked == ~TickedExists
NoGrant == ~GrantExists
NoCritical == ~CriticalExists
NoInteriorRepair == ~InteriorRepairExists
NoPrevOnly == ~PrevOnlyExists
NoNextOnly == ~NextOnlyExists
NoTimeout == ~TimeoutExists
NoHandoff == ~HandoffExists
NoRelease == ~ReleaseExists

UnfairSpec == Init /\ [][Next]_Obs

NoPredecessorRepairFairness ==
    /\ \A p \in Proc : WF_Obs(WaitTick(p))
    /\ \A p \in Proc : WF_Obs(GrantHead(p))
    /\ \A p \in Proc : WF_Obs(EnterCritical(p))
    /\ \A p \in Proc : WF_Obs(RequestTimeout(p))
    /\ \A p \in Proc : WF_Obs(RepairSuccessor(p))
    /\ \A p \in Proc : WF_Obs(DetachTimedOut(p))
    /\ \A p \in Proc : WF_Obs(FinishTimeout(p))
    /\ \A p \in Proc : WF_Obs(BeginRelease(p))
    /\ \A p \in Proc : WF_Obs(PassOrFree(p))
    /\ \A p \in Proc : WF_Obs(FinishRelease(p))
NoPredecessorRepairFairSpec ==
    Init /\ [][Next]_Obs /\ NoPredecessorRepairFairness

NoEntryFairness ==
    /\ \A p \in Proc : WF_Obs(WaitTick(p))
    /\ \A p \in Proc : WF_Obs(GrantHead(p))
    /\ \A p \in Proc : WF_Obs(RequestTimeout(p))
    /\ \A p \in Proc : WF_Obs(RepairPredecessor(p))
    /\ \A p \in Proc : WF_Obs(RepairSuccessor(p))
    /\ \A p \in Proc : WF_Obs(DetachTimedOut(p))
    /\ \A p \in Proc : WF_Obs(FinishTimeout(p))
    /\ \A p \in Proc : WF_Obs(BeginRelease(p))
    /\ \A p \in Proc : WF_Obs(PassOrFree(p))
    /\ \A p \in Proc : WF_Obs(FinishRelease(p))
NoEntryFairSpec == Init /\ [][Next]_Obs /\ NoEntryFairness

=============================================================================
