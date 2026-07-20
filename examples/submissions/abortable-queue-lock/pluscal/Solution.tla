------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Sequences, FiniteSets

CONSTANTS Proc, None, MaxAttempt, MaxDelay

Phase == {"outside", "queued", "timeoutRepair", "detached",
          "granted", "critical", "releasing", "done"}
Outcome == {"none", "acquired", "timeout"}
MaybeProc == Proc \cup {None}
AttemptCount == 0..MaxAttempt
Delay == 0..MaxDelay
ProcSeq == Seq(Proc)
LinkMap == [Proc -> MaybeProc]

PreOutcomePhases == {"queued", "timeoutRepair", "granted"}
QueuePhases == {"queued", "timeoutRepair", "granted",
                "critical", "releasing"}

InSeq(s, x) == \E i \in 1..Len(s) : s[i] = x
Position(s, x) == CHOOSE i \in 1..Len(s) : s[i] = x
Without(s, x) == SelectSeq(s, LAMBDA y : y # x)

BeginAgents == {"begin"} \X Proc
TickAgents == {"tick"} \X Proc
GrantAgents == {"grant"} \X Proc
EnterAgents == {"enter"} \X Proc
TimeoutAgents == {"timeout"} \X Proc
RepairPredAgents == {"repair-pred"} \X Proc
RepairSuccAgents == {"repair-succ"} \X Proc
DetachAgents == {"detach"} \X Proc
FinishTimeoutAgents == {"finish-timeout"} \X Proc
BeginReleaseAgents == {"begin-release"} \X Proc
PassAgents == {"pass"} \X Proc
FinishReleaseAgents == {"finish-release"} \X Proc

(* --algorithm AbortableQueueLock {
variables
  phase = [p \in Proc |-> "outside"],
  queue = <<>>,
  tail = None,
  pred = [p \in Proc |-> None],
  succ = [p \in Proc |-> None],
  owner = None,
  repairing = None,
  prevFixed = [p \in Proc |-> FALSE],
  nextFixed = [p \in Proc |-> FALSE],
  budget = [p \in Proc |-> 0],
  grant = [p \in Proc |-> FALSE],
  outcome = [p \in Proc |-> "none"],
  attempts = [p \in Proc |-> 0],
  acquisitions = [p \in Proc |-> 0],
  timeouts = [p \in Proc |-> 0],
  entered = <<>>,
  cancelled = <<>>;

process (BeginAgent \in BeginAgents) {
BeginLoop:
  while (TRUE) {
    await phase[self[2]] = "outside"
          /\ attempts[self[2]] < MaxAttempt
          /\ repairing = None;
    phase[self[2]] := "queued" ||
    queue := Append(queue, self[2]) ||
    pred[self[2]] := tail ||
    succ := IF tail = None
            THEN [succ EXCEPT ![self[2]] = None]
            ELSE [succ EXCEPT ![tail] = self[2], ![self[2]] = None] ||
    tail := self[2] ||
    budget[self[2]] := MaxDelay ||
    grant[self[2]] := FALSE ||
    outcome[self[2]] := "none" ||
    attempts[self[2]] := attempts[self[2]] + 1 ||
    prevFixed[self[2]] := FALSE ||
    nextFixed[self[2]] := FALSE;
  };
}

fair process (TickAgent \in TickAgents) {
TickLoop:
  while (TRUE) {
    await phase[self[2]] = "queued"
          /\ ~(Len(queue) > 0 /\ queue[1] = self[2] /\ owner = None)
          /\ budget[self[2]] > 0;
    budget[self[2]] := budget[self[2]] - 1;
  };
}

fair process (GrantAgent \in GrantAgents) {
GrantLoop:
  while (TRUE) {
    await repairing = None
          /\ phase[self[2]] = "queued"
          /\ Len(queue) > 0
          /\ queue[1] = self[2]
          /\ owner = None;
    phase[self[2]] := "granted" ||
    grant[self[2]] := TRUE;
  };
}

fair process (EnterAgent \in EnterAgents) {
EnterLoop:
  while (TRUE) {
    await repairing = None
          /\ phase[self[2]] = "granted"
          /\ grant[self[2]]
          /\ Len(queue) > 0
          /\ queue[1] = self[2]
          /\ owner = None;
    owner := self[2] ||
    phase[self[2]] := "critical" ||
    grant[self[2]] := FALSE ||
    outcome[self[2]] := "acquired" ||
    acquisitions[self[2]] := acquisitions[self[2]] + 1 ||
    entered := Append(entered, self[2]);
  };
}

fair process (TimeoutAgent \in TimeoutAgents) {
TimeoutLoop:
  while (TRUE) {
    await repairing = None
          /\ phase[self[2]] = "queued"
          /\ budget[self[2]] = 0
          /\ ~(Len(queue) > 0 /\ queue[1] = self[2] /\ owner = None);
    repairing := self[2] ||
    phase[self[2]] := "timeoutRepair" ||
    prevFixed[self[2]] := (pred[self[2]] = None) ||
    nextFixed[self[2]] := (succ[self[2]] = None);
  };
}

fair process (RepairPredAgent \in RepairPredAgents) {
RepairPredLoop:
  while (TRUE) {
    await repairing = self[2]
          /\ phase[self[2]] = "timeoutRepair"
          /\ ~prevFixed[self[2]]
          /\ pred[self[2]] \in Proc;
    succ[pred[self[2]]] := succ[self[2]] ||
    prevFixed[self[2]] := TRUE;
  };
}

fair process (RepairSuccAgent \in RepairSuccAgents) {
RepairSuccLoop:
  while (TRUE) {
    await repairing = self[2]
          /\ phase[self[2]] = "timeoutRepair"
          /\ ~nextFixed[self[2]]
          /\ succ[self[2]] \in Proc;
    pred[succ[self[2]]] := pred[self[2]] ||
    nextFixed[self[2]] := TRUE;
  };
}

fair process (DetachAgent \in DetachAgents) {
DetachLoop:
  while (TRUE) {
    await repairing = self[2]
          /\ phase[self[2]] = "timeoutRepair"
          /\ prevFixed[self[2]]
          /\ nextFixed[self[2]];
    phase[self[2]] := "detached" ||
    queue := Without(queue, self[2]) ||
    tail := IF tail = self[2] THEN pred[self[2]] ELSE tail ||
    pred[self[2]] := None ||
    succ[self[2]] := None ||
    repairing := None ||
    prevFixed[self[2]] := FALSE ||
    nextFixed[self[2]] := FALSE ||
    budget[self[2]] := 0 ||
    outcome[self[2]] := "timeout" ||
    timeouts[self[2]] := timeouts[self[2]] + 1 ||
    cancelled := Append(cancelled, self[2]);
  };
}

fair process (FinishTimeoutAgent \in FinishTimeoutAgents) {
FinishTimeoutLoop:
  while (TRUE) {
    await phase[self[2]] = "detached";
    phase[self[2]] := "outside";
  };
}

fair process (BeginReleaseAgent \in BeginReleaseAgents) {
BeginReleaseLoop:
  while (TRUE) {
    await repairing = None
          /\ owner = self[2]
          /\ phase[self[2]] = "critical";
    phase[self[2]] := "releasing";
  };
}

fair process (PassAgent \in PassAgents) {
PassLoop:
  while (TRUE) {
    await repairing = None
          /\ owner = self[2]
          /\ phase[self[2]] = "releasing"
          /\ Len(queue) > 0
          /\ queue[1] = self[2];
    with (rest = Tail(queue)) {
      queue := rest ||
      owner := None ||
      pred := IF Len(rest) = 0
              THEN [pred EXCEPT ![self[2]] = None]
              ELSE [pred EXCEPT ![self[2]] = None, ![rest[1]] = None] ||
      succ[self[2]] := None ||
      tail := IF Len(rest) = 0 THEN None ELSE tail ||
      phase := IF Len(rest) = 0
               THEN [phase EXCEPT ![self[2]] = "done"]
               ELSE [phase EXCEPT ![self[2]] = "done",
                                  ![rest[1]] = "granted"] ||
      grant := IF Len(rest) = 0
               THEN grant
               ELSE [grant EXCEPT ![rest[1]] = TRUE];
    };
  };
}

fair process (FinishReleaseAgent \in FinishReleaseAgents) {
FinishReleaseLoop:
  while (TRUE) {
    await phase[self[2]] = "done";
    phase[self[2]] := "outside";
  };
}
} *)

\* BEGIN TRANSLATION
VARIABLES phase, queue, tail, pred, succ, owner, repairing, prevFixed, 
          nextFixed, budget, grant, outcome, attempts, acquisitions, timeouts, 
          entered, cancelled

vars == << phase, queue, tail, pred, succ, owner, repairing, prevFixed, 
           nextFixed, budget, grant, outcome, attempts, acquisitions, 
           timeouts, entered, cancelled >>

ProcSet == (BeginAgents) \cup (TickAgents) \cup (GrantAgents) \cup (EnterAgents) \cup (TimeoutAgents) \cup (RepairPredAgents) \cup (RepairSuccAgents) \cup (DetachAgents) \cup (FinishTimeoutAgents) \cup (BeginReleaseAgents) \cup (PassAgents) \cup (FinishReleaseAgents)

Init == (* Global variables *)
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

BeginAgent(self) == /\ phase[self[2]] = "outside"
                       /\ attempts[self[2]] < MaxAttempt
                       /\ repairing = None
                    /\ /\ attempts' = [attempts EXCEPT ![self[2]] = attempts[self[2]] + 1]
                       /\ budget' = [budget EXCEPT ![self[2]] = MaxDelay]
                       /\ grant' = [grant EXCEPT ![self[2]] = FALSE]
                       /\ nextFixed' = [nextFixed EXCEPT ![self[2]] = FALSE]
                       /\ outcome' = [outcome EXCEPT ![self[2]] = "none"]
                       /\ phase' = [phase EXCEPT ![self[2]] = "queued"]
                       /\ pred' = [pred EXCEPT ![self[2]] = tail]
                       /\ prevFixed' = [prevFixed EXCEPT ![self[2]] = FALSE]
                       /\ queue' = Append(queue, self[2])
                       /\ succ' = (IF tail = None
                                   THEN [succ EXCEPT ![self[2]] = None]
                                   ELSE [succ EXCEPT ![tail] = self[2], ![self[2]] = None])
                       /\ tail' = self[2]
                    /\ UNCHANGED << owner, repairing, acquisitions, timeouts, 
                                    entered, cancelled >>

TickAgent(self) == /\ phase[self[2]] = "queued"
                      /\ ~(Len(queue) > 0 /\ queue[1] = self[2] /\ owner = None)
                      /\ budget[self[2]] > 0
                   /\ budget' = [budget EXCEPT ![self[2]] = budget[self[2]] - 1]
                   /\ UNCHANGED << phase, queue, tail, pred, succ, owner, 
                                   repairing, prevFixed, nextFixed, grant, 
                                   outcome, attempts, acquisitions, timeouts, 
                                   entered, cancelled >>

GrantAgent(self) == /\ repairing = None
                       /\ phase[self[2]] = "queued"
                       /\ Len(queue) > 0
                       /\ queue[1] = self[2]
                       /\ owner = None
                    /\ /\ grant' = [grant EXCEPT ![self[2]] = TRUE]
                       /\ phase' = [phase EXCEPT ![self[2]] = "granted"]
                    /\ UNCHANGED << queue, tail, pred, succ, owner, repairing, 
                                    prevFixed, nextFixed, budget, outcome, 
                                    attempts, acquisitions, timeouts, entered, 
                                    cancelled >>

EnterAgent(self) == /\ repairing = None
                       /\ phase[self[2]] = "granted"
                       /\ grant[self[2]]
                       /\ Len(queue) > 0
                       /\ queue[1] = self[2]
                       /\ owner = None
                    /\ /\ acquisitions' = [acquisitions EXCEPT ![self[2]] = acquisitions[self[2]] + 1]
                       /\ entered' = Append(entered, self[2])
                       /\ grant' = [grant EXCEPT ![self[2]] = FALSE]
                       /\ outcome' = [outcome EXCEPT ![self[2]] = "acquired"]
                       /\ owner' = self[2]
                       /\ phase' = [phase EXCEPT ![self[2]] = "critical"]
                    /\ UNCHANGED << queue, tail, pred, succ, repairing, 
                                    prevFixed, nextFixed, budget, attempts, 
                                    timeouts, cancelled >>

TimeoutAgent(self) == /\ repairing = None
                         /\ phase[self[2]] = "queued"
                         /\ budget[self[2]] = 0
                         /\ ~(Len(queue) > 0 /\ queue[1] = self[2] /\ owner = None)
                      /\ /\ nextFixed' = [nextFixed EXCEPT ![self[2]] = (succ[self[2]] = None)]
                         /\ phase' = [phase EXCEPT ![self[2]] = "timeoutRepair"]
                         /\ prevFixed' = [prevFixed EXCEPT ![self[2]] = (pred[self[2]] = None)]
                         /\ repairing' = self[2]
                      /\ UNCHANGED << queue, tail, pred, succ, owner, budget, 
                                      grant, outcome, attempts, acquisitions, 
                                      timeouts, entered, cancelled >>

RepairPredAgent(self) == /\ repairing = self[2]
                            /\ phase[self[2]] = "timeoutRepair"
                            /\ ~prevFixed[self[2]]
                            /\ pred[self[2]] \in Proc
                         /\ /\ prevFixed' = [prevFixed EXCEPT ![self[2]] = TRUE]
                            /\ succ' = [succ EXCEPT ![pred[self[2]]] = succ[self[2]]]
                         /\ UNCHANGED << phase, queue, tail, pred, owner, 
                                         repairing, nextFixed, budget, grant, 
                                         outcome, attempts, acquisitions, 
                                         timeouts, entered, cancelled >>

RepairSuccAgent(self) == /\ repairing = self[2]
                            /\ phase[self[2]] = "timeoutRepair"
                            /\ ~nextFixed[self[2]]
                            /\ succ[self[2]] \in Proc
                         /\ /\ nextFixed' = [nextFixed EXCEPT ![self[2]] = TRUE]
                            /\ pred' = [pred EXCEPT ![succ[self[2]]] = pred[self[2]]]
                         /\ UNCHANGED << phase, queue, tail, succ, owner, 
                                         repairing, prevFixed, budget, grant, 
                                         outcome, attempts, acquisitions, 
                                         timeouts, entered, cancelled >>

DetachAgent(self) == /\ repairing = self[2]
                        /\ phase[self[2]] = "timeoutRepair"
                        /\ prevFixed[self[2]]
                        /\ nextFixed[self[2]]
                     /\ /\ budget' = [budget EXCEPT ![self[2]] = 0]
                        /\ cancelled' = Append(cancelled, self[2])
                        /\ nextFixed' = [nextFixed EXCEPT ![self[2]] = FALSE]
                        /\ outcome' = [outcome EXCEPT ![self[2]] = "timeout"]
                        /\ phase' = [phase EXCEPT ![self[2]] = "detached"]
                        /\ pred' = [pred EXCEPT ![self[2]] = None]
                        /\ prevFixed' = [prevFixed EXCEPT ![self[2]] = FALSE]
                        /\ queue' = Without(queue, self[2])
                        /\ repairing' = None
                        /\ succ' = [succ EXCEPT ![self[2]] = None]
                        /\ tail' = (IF tail = self[2] THEN pred[self[2]] ELSE tail)
                        /\ timeouts' = [timeouts EXCEPT ![self[2]] = timeouts[self[2]] + 1]
                     /\ UNCHANGED << owner, grant, attempts, acquisitions, 
                                     entered >>

FinishTimeoutAgent(self) == /\ phase[self[2]] = "detached"
                            /\ phase' = [phase EXCEPT ![self[2]] = "outside"]
                            /\ UNCHANGED << queue, tail, pred, succ, owner, 
                                            repairing, prevFixed, nextFixed, 
                                            budget, grant, outcome, attempts, 
                                            acquisitions, timeouts, entered, 
                                            cancelled >>

BeginReleaseAgent(self) == /\ repairing = None
                              /\ owner = self[2]
                              /\ phase[self[2]] = "critical"
                           /\ phase' = [phase EXCEPT ![self[2]] = "releasing"]
                           /\ UNCHANGED << queue, tail, pred, succ, owner, 
                                           repairing, prevFixed, nextFixed, 
                                           budget, grant, outcome, attempts, 
                                           acquisitions, timeouts, entered, 
                                           cancelled >>

PassAgent(self) == /\ repairing = None
                      /\ owner = self[2]
                      /\ phase[self[2]] = "releasing"
                      /\ Len(queue) > 0
                      /\ queue[1] = self[2]
                   /\ LET rest == Tail(queue) IN
                        /\ grant' = (IF Len(rest) = 0
                                     THEN grant
                                     ELSE [grant EXCEPT ![rest[1]] = TRUE])
                        /\ owner' = None
                        /\ phase' = (IF Len(rest) = 0
                                     THEN [phase EXCEPT ![self[2]] = "done"]
                                     ELSE [phase EXCEPT ![self[2]] = "done",
                                                        ![rest[1]] = "granted"])
                        /\ pred' = (IF Len(rest) = 0
                                    THEN [pred EXCEPT ![self[2]] = None]
                                    ELSE [pred EXCEPT ![self[2]] = None, ![rest[1]] = None])
                        /\ queue' = rest
                        /\ succ' = [succ EXCEPT ![self[2]] = None]
                        /\ tail' = (IF Len(rest) = 0 THEN None ELSE tail)
                   /\ UNCHANGED << repairing, prevFixed, nextFixed, budget, 
                                   outcome, attempts, acquisitions, timeouts, 
                                   entered, cancelled >>

FinishReleaseAgent(self) == /\ phase[self[2]] = "done"
                            /\ phase' = [phase EXCEPT ![self[2]] = "outside"]
                            /\ UNCHANGED << queue, tail, pred, succ, owner, 
                                            repairing, prevFixed, nextFixed, 
                                            budget, grant, outcome, attempts, 
                                            acquisitions, timeouts, entered, 
                                            cancelled >>

Next == (\E self \in BeginAgents: BeginAgent(self))
           \/ (\E self \in TickAgents: TickAgent(self))
           \/ (\E self \in GrantAgents: GrantAgent(self))
           \/ (\E self \in EnterAgents: EnterAgent(self))
           \/ (\E self \in TimeoutAgents: TimeoutAgent(self))
           \/ (\E self \in RepairPredAgents: RepairPredAgent(self))
           \/ (\E self \in RepairSuccAgents: RepairSuccAgent(self))
           \/ (\E self \in DetachAgents: DetachAgent(self))
           \/ (\E self \in FinishTimeoutAgents: FinishTimeoutAgent(self))
           \/ (\E self \in BeginReleaseAgents: BeginReleaseAgent(self))
           \/ (\E self \in PassAgents: PassAgent(self))
           \/ (\E self \in FinishReleaseAgents: FinishReleaseAgent(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in TickAgents : WF_vars(TickAgent(self))
        /\ \A self \in GrantAgents : WF_vars(GrantAgent(self))
        /\ \A self \in EnterAgents : WF_vars(EnterAgent(self))
        /\ \A self \in TimeoutAgents : WF_vars(TimeoutAgent(self))
        /\ \A self \in RepairPredAgents : WF_vars(RepairPredAgent(self))
        /\ \A self \in RepairSuccAgents : WF_vars(RepairSuccAgent(self))
        /\ \A self \in DetachAgents : WF_vars(DetachAgent(self))
        /\ \A self \in FinishTimeoutAgents : WF_vars(FinishTimeoutAgent(self))
        /\ \A self \in BeginReleaseAgents : WF_vars(BeginReleaseAgent(self))
        /\ \A self \in PassAgents : WF_vars(PassAgent(self))
        /\ \A self \in FinishReleaseAgents : WF_vars(FinishReleaseAgent(self))

\* END TRANSLATION

BeginTry(p) == p \in Proc /\ BeginAgent(<<"begin", p>>)
WaitTick(p) == p \in Proc /\ TickAgent(<<"tick", p>>)
GrantHead(p) == p \in Proc /\ GrantAgent(<<"grant", p>>)
EnterCritical(p) == p \in Proc /\ EnterAgent(<<"enter", p>>)
RequestTimeout(p) == p \in Proc /\ TimeoutAgent(<<"timeout", p>>)
RepairPredecessor(p) ==
    p \in Proc /\ RepairPredAgent(<<"repair-pred", p>>)
RepairSuccessor(p) ==
    p \in Proc /\ RepairSuccAgent(<<"repair-succ", p>>)
DetachTimedOut(p) == p \in Proc /\ DetachAgent(<<"detach", p>>)
FinishTimeout(p) ==
    p \in Proc /\ FinishTimeoutAgent(<<"finish-timeout", p>>)
BeginRelease(p) ==
    p \in Proc /\ BeginReleaseAgent(<<"begin-release", p>>)
PassOrFree(p) == p \in Proc /\ PassAgent(<<"pass", p>>)
FinishRelease(p) ==
    p \in Proc /\ FinishReleaseAgent(<<"finish-release", p>>)

TypeOK ==
    /\ Cardinality(Proc) >= 3
    /\ None \notin Proc
    /\ MaxAttempt \in Nat \ {0}
    /\ MaxDelay \in Nat \ {0}
    /\ phase \in [Proc -> Phase]
    /\ queue \in ProcSeq
    /\ tail \in MaybeProc
    /\ pred \in LinkMap
    /\ succ \in LinkMap
    /\ owner \in MaybeProc
    /\ repairing \in MaybeProc
    /\ prevFixed \in [Proc -> BOOLEAN]
    /\ nextFixed \in [Proc -> BOOLEAN]
    /\ budget \in [Proc -> Delay]
    /\ grant \in [Proc -> BOOLEAN]
    /\ outcome \in [Proc -> Outcome]
    /\ attempts \in [Proc -> AttemptCount]
    /\ acquisitions \in [Proc -> AttemptCount]
    /\ timeouts \in [Proc -> AttemptCount]
    /\ entered \in ProcSeq
    /\ cancelled \in ProcSeq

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
         /\ prevFixed[r] => succ[pred[r]] = succ[r]
         /\ ~prevFixed[r] => succ[pred[r]] = r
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
