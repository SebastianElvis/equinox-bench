------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Proc, None, MaxAttempt, MaxDelay

Phases == {"outside", "queued", "timeoutRepair", "detached",
           "granted", "critical", "releasing", "done"}
Outcomes == {"none", "acquired", "timeout"}
PreOutcomePhases == {"queued", "timeoutRepair", "granted"}
QueuePhases == {"queued", "timeoutRepair", "granted",
                "critical", "releasing"}

VARIABLES phase, queue, tail, pred, succ, owner, repairing,
          prevFixed, nextFixed, budget, grant, outcome,
          attempts, acquisitions, timeouts, entered, cancelled

vars == <<phase, queue, tail, pred, succ, owner, repairing,
          prevFixed, nextFixed, budget, grant, outcome,
          attempts, acquisitions, timeouts, entered, cancelled>>

InSeq(s, x) == \E i \in 1..Len(s) : s[i] = x
Position(s, x) == CHOOSE i \in 1..Len(s) : s[i] = x
Without(s, x) == SelectSeq(s, LAMBDA y : y # x)
Eligible(p) ==
    /\ Len(queue) > 0
    /\ queue[1] = p
    /\ owner = None

Init ==
    /\ phase = [p \in Proc |-> "outside"]
    /\ queue = <<>>
    /\ tail = None
    /\ pred = [p \in Proc |-> None]
    /\ succ = [p \in Proc |-> None]
    /\ owner = None
    /\ repairing = None
    /\ prevFixed = [p \in Proc |-> FALSE]
    /\ nextFixed = [p \in Proc |-> FALSE]
    /\ budget = [p \in Proc |-> 0]
    /\ grant = [p \in Proc |-> FALSE]
    /\ outcome = [p \in Proc |-> "none"]
    /\ attempts = [p \in Proc |-> 0]
    /\ acquisitions = [p \in Proc |-> 0]
    /\ timeouts = [p \in Proc |-> 0]
    /\ entered = <<>>
    /\ cancelled = <<>>

BeginTry(p) ==
    /\ p \in Proc
    /\ phase[p] = "outside"
    /\ attempts[p] < MaxAttempt
    /\ repairing = None
    /\ phase' = [phase EXCEPT ![p] = "queued"]
    /\ queue' = Append(queue, p)
    /\ pred' = [pred EXCEPT ![p] = tail]
    /\ succ' =
         IF tail = None
         THEN [succ EXCEPT ![p] = None]
         ELSE [succ EXCEPT ![tail] = p, ![p] = None]
    /\ tail' = p
    /\ budget' = [budget EXCEPT ![p] = MaxDelay]
    /\ grant' = [grant EXCEPT ![p] = FALSE]
    /\ outcome' = [outcome EXCEPT ![p] = "none"]
    /\ attempts' = [attempts EXCEPT ![p] = @ + 1]
    /\ prevFixed' = [prevFixed EXCEPT ![p] = FALSE]
    /\ nextFixed' = [nextFixed EXCEPT ![p] = FALSE]
    /\ UNCHANGED <<owner, repairing, acquisitions, timeouts,
                   entered, cancelled>>

WaitTick(p) ==
    /\ p \in Proc
    /\ phase[p] = "queued"
    /\ ~Eligible(p)
    /\ budget[p] > 0
    /\ budget' = [budget EXCEPT ![p] = @ - 1]
    /\ UNCHANGED <<phase, queue, tail, pred, succ, owner, repairing,
                   prevFixed, nextFixed, grant, outcome, attempts,
                   acquisitions, timeouts, entered, cancelled>>

GrantHead(p) ==
    /\ p \in Proc
    /\ repairing = None
    /\ phase[p] = "queued"
    /\ Eligible(p)
    /\ phase' = [phase EXCEPT ![p] = "granted"]
    /\ grant' = [grant EXCEPT ![p] = TRUE]
    /\ UNCHANGED <<queue, tail, pred, succ, owner, repairing,
                   prevFixed, nextFixed, budget, outcome, attempts,
                   acquisitions, timeouts, entered, cancelled>>

EnterCritical(p) ==
    /\ p \in Proc
    /\ repairing = None
    /\ phase[p] = "granted"
    /\ grant[p]
    /\ Eligible(p)
    /\ owner' = p
    /\ phase' = [phase EXCEPT ![p] = "critical"]
    /\ grant' = [grant EXCEPT ![p] = FALSE]
    /\ outcome' = [outcome EXCEPT ![p] = "acquired"]
    /\ acquisitions' = [acquisitions EXCEPT ![p] = @ + 1]
    /\ entered' = Append(entered, p)
    /\ UNCHANGED <<queue, tail, pred, succ, repairing,
                   prevFixed, nextFixed, budget, attempts,
                   timeouts, cancelled>>

RequestTimeout(p) ==
    /\ p \in Proc
    /\ repairing = None
    /\ phase[p] = "queued"
    /\ budget[p] \in 0..MaxDelay
    /\ ~Eligible(p)
    /\ repairing' = p
    /\ phase' = [phase EXCEPT ![p] = "timeoutRepair"]
    /\ prevFixed' = [prevFixed EXCEPT ![p] = (pred[p] = None)]
    /\ nextFixed' = [nextFixed EXCEPT ![p] = (succ[p] = None)]
    /\ UNCHANGED <<queue, tail, pred, succ, owner, budget, grant,
                   outcome, attempts, acquisitions, timeouts,
                   entered, cancelled>>

RepairPredecessor(p) ==
    /\ p \in Proc
    /\ repairing = p
    /\ phase[p] = "timeoutRepair"
    /\ ~prevFixed[p]
    /\ pred[p] \in Proc
    /\ succ' = [succ EXCEPT ![pred[p]] = succ[p]]
    /\ prevFixed' = [prevFixed EXCEPT ![p] = TRUE]
    /\ UNCHANGED <<phase, queue, tail, pred, owner, repairing,
                   nextFixed, budget, grant, outcome, attempts,
                   acquisitions, timeouts, entered, cancelled>>

RepairSuccessor(p) ==
    /\ p \in Proc
    /\ repairing = p
    /\ phase[p] = "timeoutRepair"
    /\ ~nextFixed[p]
    /\ succ[p] \in Proc
    /\ pred' = [pred EXCEPT ![succ[p]] = pred[p]]
    /\ nextFixed' = [nextFixed EXCEPT ![p] = TRUE]
    /\ UNCHANGED <<phase, queue, tail, succ, owner, repairing,
                   prevFixed, budget, grant, outcome, attempts,
                   acquisitions, timeouts, entered, cancelled>>

DetachTimedOut(p) ==
    /\ p \in Proc
    /\ repairing = p
    /\ phase[p] = "timeoutRepair"
    /\ prevFixed[p]
    /\ nextFixed[p]
    /\ phase' = [phase EXCEPT ![p] = "detached"]
    /\ queue' = Without(queue, p)
    /\ tail' = IF tail = p THEN pred[p] ELSE tail
    /\ pred' = [pred EXCEPT ![p] = None]
    /\ succ' = [succ EXCEPT ![p] = None]
    /\ repairing' = None
    /\ prevFixed' = [prevFixed EXCEPT ![p] = FALSE]
    /\ nextFixed' = [nextFixed EXCEPT ![p] = FALSE]
    /\ budget' = [budget EXCEPT ![p] = 0]
    /\ outcome' = [outcome EXCEPT ![p] = "timeout"]
    /\ timeouts' = [timeouts EXCEPT ![p] = @ + 1]
    /\ cancelled' = Append(cancelled, p)
    /\ UNCHANGED <<owner, grant, attempts, acquisitions, entered>>

FinishTimeout(p) ==
    /\ p \in Proc
    /\ phase[p] = "detached"
    /\ phase' = [phase EXCEPT ![p] = "outside"]
    /\ UNCHANGED <<queue, tail, pred, succ, owner, repairing,
                   prevFixed, nextFixed, budget, grant, outcome,
                   attempts, acquisitions, timeouts, entered, cancelled>>

BeginRelease(p) ==
    /\ p \in Proc
    /\ repairing = None
    /\ owner = p
    /\ phase[p] = "critical"
    /\ phase' = [phase EXCEPT ![p] = "releasing"]
    /\ UNCHANGED <<queue, tail, pred, succ, owner, repairing,
                   prevFixed, nextFixed, budget, grant, outcome,
                   attempts, acquisitions, timeouts, entered, cancelled>>

PassOrFree(p) ==
    /\ p \in Proc
    /\ repairing = None
    /\ owner = p
    /\ phase[p] = "releasing"
    /\ Len(queue) > 0
    /\ queue[1] = p
    /\ LET rest == Tail(queue) IN
         /\ queue' = rest
         /\ owner' = None
         /\ pred' =
              IF Len(rest) = 0
              THEN [pred EXCEPT ![p] = None]
              ELSE [pred EXCEPT ![p] = None, ![rest[1]] = None]
         /\ succ' = [succ EXCEPT ![p] = None]
         /\ tail' = IF Len(rest) = 0 THEN None ELSE tail
         /\ phase' =
              IF Len(rest) = 0
              THEN [phase EXCEPT ![p] = "done"]
              ELSE [phase EXCEPT ![p] = "done",
                                  ![rest[1]] = "granted"]
         /\ grant' =
              IF Len(rest) = 0
              THEN grant
              ELSE [grant EXCEPT ![rest[1]] = TRUE]
    /\ UNCHANGED <<repairing, prevFixed, nextFixed, budget, outcome,
                   attempts, acquisitions, timeouts, entered, cancelled>>

FinishRelease(p) ==
    /\ p \in Proc
    /\ phase[p] = "done"
    /\ phase' = [phase EXCEPT ![p] = "outside"]
    /\ UNCHANGED <<queue, tail, pred, succ, owner, repairing,
                   prevFixed, nextFixed, budget, grant, outcome,
                   attempts, acquisitions, timeouts, entered, cancelled>>

Next ==
    \/ \E p \in Proc : BeginTry(p)
    \/ \E p \in Proc : WaitTick(p)
    \/ \E p \in Proc : GrantHead(p)
    \/ \E p \in Proc : EnterCritical(p)
    \/ \E p \in Proc : RequestTimeout(p)
    \/ \E p \in Proc : RepairPredecessor(p)
    \/ \E p \in Proc : RepairSuccessor(p)
    \/ \E p \in Proc : DetachTimedOut(p)
    \/ \E p \in Proc : FinishTimeout(p)
    \/ \E p \in Proc : BeginRelease(p)
    \/ \E p \in Proc : PassOrFree(p)
    \/ \E p \in Proc : FinishRelease(p)

Fairness ==
    /\ \A p \in Proc : WF_vars(WaitTick(p))
    /\ \A p \in Proc : WF_vars(GrantHead(p))
    /\ \A p \in Proc : WF_vars(EnterCritical(p))
    /\ \A p \in Proc : WF_vars(RequestTimeout(p))
    /\ \A p \in Proc : WF_vars(RepairPredecessor(p))
    /\ \A p \in Proc : WF_vars(RepairSuccessor(p))
    /\ \A p \in Proc : WF_vars(DetachTimedOut(p))
    /\ \A p \in Proc : WF_vars(FinishTimeout(p))
    /\ \A p \in Proc : WF_vars(BeginRelease(p))
    /\ \A p \in Proc : WF_vars(PassOrFree(p))
    /\ \A p \in Proc : WF_vars(FinishRelease(p))

Spec == Init /\ [][Next]_vars /\ Fairness

TypeOK ==
    /\ Cardinality(Proc) >= 3
    /\ None \notin Proc
    /\ MaxAttempt \in Nat \ {0}
    /\ MaxDelay \in Nat \ {0}
    /\ phase \in [Proc -> Phases]
    /\ queue \in Seq(Proc)
    /\ tail \in Proc \cup {None}
    /\ pred \in [Proc -> Proc \cup {None}]
    /\ succ \in [Proc -> Proc \cup {None}]
    /\ owner \in Proc \cup {None}
    /\ repairing \in Proc \cup {None}
    /\ prevFixed \in [Proc -> BOOLEAN]
    /\ nextFixed \in [Proc -> BOOLEAN]
    /\ budget \in [Proc -> 0..MaxDelay]
    /\ grant \in [Proc -> BOOLEAN]
    /\ outcome \in [Proc -> Outcomes]
    /\ attempts \in [Proc -> 0..MaxAttempt]
    /\ acquisitions \in [Proc -> 0..MaxAttempt]
    /\ timeouts \in [Proc -> 0..MaxAttempt]
    /\ entered \in Seq(Proc)
    /\ cancelled \in Seq(Proc)

NoDuplicates ==
    \A i, j \in 1..Len(queue) : i # j => queue[i] # queue[j]

QueueMembership ==
    \A p \in Proc :
      InSeq(queue, p) <=> phase[p] \in QueuePhases

TailSafety ==
    /\ (Len(queue) = 0) <=> (tail = None)
    /\ Len(queue) > 0 => tail = queue[Len(queue)]

OwnerSafety ==
    /\ owner = None \/ /\ Len(queue) > 0
                        /\ queue[1] = owner
                        /\ phase[owner] \in {"critical", "releasing"}
    /\ \A p \in Proc :
         phase[p] \in {"critical", "releasing"} <=> owner = p

GrantSafety ==
    /\ Cardinality({p \in Proc : grant[p]}) <= 1
    /\ \A p \in Proc :
         grant[p] <=> phase[p] = "granted"
    /\ \A p \in Proc :
         phase[p] = "granted" =>
           /\ owner = None
           /\ Len(queue) > 0
           /\ queue[1] = p

StableLinks ==
    repairing = None =>
      \A p \in Proc :
        IF InSeq(queue, p)
        THEN LET i == Position(queue, p) IN
             /\ pred[p] = IF i = 1 THEN None ELSE queue[i - 1]
             /\ succ[p] = IF i = Len(queue) THEN None ELSE queue[i + 1]
        ELSE /\ pred[p] = None
             /\ succ[p] = None

RepairLinks ==
    repairing # None =>
      /\ repairing \in Proc
      /\ phase[repairing] = "timeoutRepair"
      /\ InSeq(queue, repairing)
      /\ pred[repairing] \in Proc
      /\ LET r == repairing IN
         /\ prevFixed[r] =>
              succ[pred[r]] = succ[r]
         /\ ~prevFixed[r] =>
              succ[pred[r]] = r
         /\ nextFixed[r] =>
              (succ[r] = None \/ pred[succ[r]] = pred[r])
         /\ ~nextFixed[r] =>
              /\ succ[r] \in Proc
              /\ pred[succ[r]] = r

Accounting ==
    \A p \in Proc :
      /\ acquisitions[p] + timeouts[p] <= attempts[p]
      /\ attempts[p] =
           acquisitions[p] + timeouts[p] +
             IF phase[p] \in PreOutcomePhases THEN 1 ELSE 0
      /\ (outcome[p] = "none") <=>
           (attempts[p] > acquisitions[p] + timeouts[p] \/
             attempts[p] = 0)
      /\ phase[p] = "detached" => outcome[p] = "timeout"
      /\ phase[p] \in {"critical", "releasing", "done"} =>
           outcome[p] = "acquired"

Safety ==
    /\ TypeOK
    /\ NoDuplicates
    /\ QueueMembership
    /\ TailSafety
    /\ OwnerSafety
    /\ GrantSafety
    /\ StableLinks
    /\ RepairLinks
    /\ Accounting

Liveness ==
    \A p \in Proc :
      /\ (attempts[p] > acquisitions[p] + timeouts[p]) ~>
           (attempts[p] = acquisitions[p] + timeouts[p])
      /\ (phase[p] \in {"critical", "releasing", "done", "detached"}) ~>
           (phase[p] = "outside")

StateConstraint ==
    /\ Len(queue) <= Cardinality(Proc)
    /\ Len(entered) <= Cardinality(Proc) * MaxAttempt
    /\ Len(cancelled) <= Cardinality(Proc) * MaxAttempt

=============================================================================
