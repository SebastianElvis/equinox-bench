----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANTS Node, MaxLease, MaxFaults, Majority, None

MaybeNode == Node \cup {None}
Prefix(s, t) == Len(s) <= Len(t) /\ s = SubSeq(t, 1, Len(s))
Connected(up, reachable) == {n \in Node : up[n] /\ reachable[n]}
HasQuorum(up, reachable) ==
    Cardinality(Connected(up, reachable)) >= Majority

(* --algorithm FailoverCheckpoint {
variables
  up = [n \in Node |-> TRUE],
  reachable = [n \in Node |-> TRUE],
  leader = None,
  log = <<>>,
  replicas = [n \in Node |-> <<>>],
  executed = [n \in Node |-> 0],
  currentLease = [n \in Node |-> 0],
  leaseTarget = [n \in Node |-> None],
  canCheckpoint = [n \in Node |-> FALSE],
  takingCheckpoint = [n \in Node |-> FALSE],
  timedOut = {},
  votePayload = [n \in Node |-> 0],
  checkpoint = 0,
  faultsUsed = 0;

process (Failer \in Node) {
FailLoop:
  while (TRUE) {
    await up[self] /\ faultsUsed < MaxFaults;
    up[self] := FALSE;
    leader := IF leader = self THEN None ELSE leader;
    executed[self] := 0;
    currentLease[self] := 0;
    leaseTarget[self] := None;
    canCheckpoint[self] := FALSE;
    takingCheckpoint[self] := FALSE;
    faultsUsed := faultsUsed + 1;
  };
}

fair process (Recoverer \in Node) {
RecoverLoop:
  while (TRUE) {
    await ~up[self];
    up[self] := TRUE;
    replicas[self] := log;
    executed[self] := checkpoint;
    currentLease[self] := 0;
    leaseTarget[self] := None;
    canCheckpoint[self] := FALSE;
    takingCheckpoint[self] := FALSE;
  };
}

process (LinkBreaker \in Node) {
BreakLoop:
  while (TRUE) {
    await reachable[self] /\ faultsUsed < MaxFaults;
    reachable[self] := FALSE;
    faultsUsed := faultsUsed + 1;
  };
}

fair process (LinkRestorer \in Node) {
RestoreLoop:
  while (TRUE) {
    await ~reachable[self];
    reachable[self] := TRUE;
  };
}

fair process (Elector \in Node) {
ElectLoop:
  while (TRUE) {
    await leader = None /\ up[self] /\ reachable[self]
          /\ HasQuorum(up, reachable)
          /\ replicas[self] = log /\ executed[self] = Len(log)
          /\ ~takingCheckpoint[self];
    leader := self;
    canCheckpoint[self] := FALSE;
  };
}

process (Issuer \in Node) {
IssueLoop:
  while (TRUE) {
    await leader \in Node /\ up[leader] /\ reachable[leader]
          /\ HasQuorum(up, reachable)
          /\ self # leader /\ up[self] /\ reachable[self]
          /\ Len(log) < MaxLease
          /\ (\/ currentLease[leader] = 0
              \/ currentLease[leader] \in timedOut
              \/ /\ leaseTarget[leader] \in Node
                 /\ up[leaseTarget[leader]]
                 /\ reachable[leaseTarget[leader]]
                 /\ votePayload[leaseTarget[leader]]
                       > currentLease[leader]);
    replicas :=
      [n \in Node |->
        IF n \in Connected(up, reachable) /\ replicas[n] = log
        THEN Append(replicas[n], self)
        ELSE replicas[n]];
    currentLease[leader] := Len(log) + 1;
    leaseTarget[leader] := self;
    log := Append(log, self);
  };
}

fair process (Propagator \in (Node \X Node)) {
PropagateLoop:
  while (TRUE) {
    await self[1] # self[2]
          /\ up[self[1]] /\ up[self[2]]
          /\ reachable[self[1]] /\ reachable[self[2]]
          /\ Len(replicas[self[2]]) < Len(replicas[self[1]]);
    replicas[self[2]] :=
      Append(replicas[self[2]],
             replicas[self[1]][Len(replicas[self[2]]) + 1]);
  };
}

fair process (Executor \in Node) {
ExecuteLoop:
  while (TRUE) {
    await up[self] /\ ~takingCheckpoint[self]
          /\ executed[self] < Len(replicas[self]);
    with (k = executed[self] + 1,
          target = replicas[self][executed[self] + 1]) {
      executed[self] := k;
      if (self # leader) {
        currentLease[self] := k;
        leaseTarget[self] := target;
      };
      canCheckpoint[self] :=
        self # leader /\ target = self /\ k \notin timedOut;
    };
  };
}

fair process (CheckpointStarter \in Node) {
StartLoop:
  while (TRUE) {
    await up[self] /\ canCheckpoint[self]
          /\ ~takingCheckpoint[self] /\ self # leader;
    takingCheckpoint[self] := TRUE;
  };
}

fair process (CheckpointFinisher \in Node) {
FinishLoop:
  while (TRUE) {
    await up[self] /\ takingCheckpoint[self] /\ self # leader;
    checkpoint :=
      IF checkpoint < executed[self] THEN executed[self] ELSE checkpoint;
    votePayload[self] := executed[self] + 1;
    takingCheckpoint[self] := FALSE;
    canCheckpoint[self] := FALSE;
    currentLease[self] := 0;
    leaseTarget[self] := None;
  };
}

process (LeaseExpirer \in 1..MaxLease) {
ExpireLoop:
  while (TRUE) {
    await self \in 1..Len(log) /\ self \notin timedOut;
    timedOut := timedOut \cup {self};
    canCheckpoint :=
      [n \in Node |->
        IF currentLease[n] = self THEN FALSE ELSE canCheckpoint[n]];
    takingCheckpoint :=
      [n \in Node |->
        IF currentLease[n] = self THEN FALSE ELSE takingCheckpoint[n]];
  };
}
} *)

\* BEGIN TRANSLATION
VARIABLES up, reachable, leader, log, replicas, executed, currentLease,
          leaseTarget, canCheckpoint, takingCheckpoint, timedOut, votePayload,
          checkpoint, faultsUsed

vars == << up, reachable, leader, log, replicas, executed, currentLease,
           leaseTarget, canCheckpoint, takingCheckpoint, timedOut,
           votePayload, checkpoint, faultsUsed >>

ProcSet == (Node) \cup (Node) \cup (Node) \cup (Node) \cup (Node) \cup (Node) \cup ((Node \X Node)) \cup (Node) \cup (Node) \cup (Node) \cup (1..MaxLease)

Init == (* Global variables *)
        /\ up = [n \in Node |-> TRUE]
        /\ reachable = [n \in Node |-> TRUE]
        /\ leader = None
        /\ log = <<>>
        /\ replicas = [n \in Node |-> <<>>]
        /\ executed = [n \in Node |-> 0]
        /\ currentLease = [n \in Node |-> 0]
        /\ leaseTarget = [n \in Node |-> None]
        /\ canCheckpoint = [n \in Node |-> FALSE]
        /\ takingCheckpoint = [n \in Node |-> FALSE]
        /\ timedOut = {}
        /\ votePayload = [n \in Node |-> 0]
        /\ checkpoint = 0
        /\ faultsUsed = 0

Failer(self) == /\ up[self] /\ faultsUsed < MaxFaults
                /\ up' = [up EXCEPT ![self] = FALSE]
                /\ leader' = (IF leader = self THEN None ELSE leader)
                /\ executed' = [executed EXCEPT ![self] = 0]
                /\ currentLease' = [currentLease EXCEPT ![self] = 0]
                /\ leaseTarget' = [leaseTarget EXCEPT ![self] = None]
                /\ canCheckpoint' = [canCheckpoint EXCEPT ![self] = FALSE]
                /\ takingCheckpoint' = [takingCheckpoint EXCEPT ![self] = FALSE]
                /\ faultsUsed' = faultsUsed + 1
                /\ UNCHANGED << reachable, log, replicas, timedOut,
                                votePayload, checkpoint >>

Recoverer(self) == /\ ~up[self]
                   /\ up' = [up EXCEPT ![self] = TRUE]
                   /\ replicas' = [replicas EXCEPT ![self] = log]
                   /\ executed' = [executed EXCEPT ![self] = checkpoint]
                   /\ currentLease' = [currentLease EXCEPT ![self] = 0]
                   /\ leaseTarget' = [leaseTarget EXCEPT ![self] = None]
                   /\ canCheckpoint' = [canCheckpoint EXCEPT ![self] = FALSE]
                   /\ takingCheckpoint' = [takingCheckpoint EXCEPT ![self] = FALSE]
                   /\ UNCHANGED << reachable, leader, log, timedOut,
                                   votePayload, checkpoint, faultsUsed >>

LinkBreaker(self) == /\ reachable[self] /\ faultsUsed < MaxFaults
                     /\ reachable' = [reachable EXCEPT ![self] = FALSE]
                     /\ faultsUsed' = faultsUsed + 1
                     /\ UNCHANGED << up, leader, log, replicas, executed,
                                     currentLease, leaseTarget, canCheckpoint,
                                     takingCheckpoint, timedOut, votePayload,
                                     checkpoint >>

LinkRestorer(self) == /\ ~reachable[self]
                      /\ reachable' = [reachable EXCEPT ![self] = TRUE]
                      /\ UNCHANGED << up, leader, log, replicas, executed,
                                      currentLease, leaseTarget, canCheckpoint,
                                      takingCheckpoint, timedOut, votePayload,
                                      checkpoint, faultsUsed >>

Elector(self) == /\ leader = None /\ up[self] /\ reachable[self]
                    /\ HasQuorum(up, reachable)
                    /\ replicas[self] = log /\ executed[self] = Len(log)
                    /\ ~takingCheckpoint[self]
                 /\ leader' = self
                 /\ canCheckpoint' = [canCheckpoint EXCEPT ![self] = FALSE]
                 /\ UNCHANGED << up, reachable, log, replicas, executed,
                                 currentLease, leaseTarget, takingCheckpoint,
                                 timedOut, votePayload, checkpoint, faultsUsed >>

Issuer(self) == /\ leader \in Node /\ up[leader] /\ reachable[leader]
                   /\ HasQuorum(up, reachable)
                   /\ self # leader /\ up[self] /\ reachable[self]
                   /\ Len(log) < MaxLease
                   /\ (\/ currentLease[leader] = 0
                       \/ currentLease[leader] \in timedOut
                       \/ /\ leaseTarget[leader] \in Node
                          /\ up[leaseTarget[leader]]
                          /\ reachable[leaseTarget[leader]]
                          /\ votePayload[leaseTarget[leader]]
                                > currentLease[leader])
                /\ replicas' = [n \in Node |->
                                 IF n \in Connected(up, reachable) /\ replicas[n] = log
                                 THEN Append(replicas[n], self)
                                 ELSE replicas[n]]
                /\ currentLease' = [currentLease EXCEPT ![leader] = Len(log) + 1]
                /\ leaseTarget' = [leaseTarget EXCEPT ![leader] = self]
                /\ log' = Append(log, self)
                /\ UNCHANGED << up, reachable, leader, executed, canCheckpoint,
                                takingCheckpoint, timedOut, votePayload,
                                checkpoint, faultsUsed >>

Propagator(self) == /\ self[1] # self[2]
                       /\ up[self[1]] /\ up[self[2]]
                       /\ reachable[self[1]] /\ reachable[self[2]]
                       /\ Len(replicas[self[2]]) < Len(replicas[self[1]])
                    /\ replicas' = [replicas EXCEPT ![self[2]] = Append(replicas[self[2]],
                                                                        replicas[self[1]][Len(replicas[self[2]]) + 1])]
                    /\ UNCHANGED << up, reachable, leader, log, executed,
                                    currentLease, leaseTarget, canCheckpoint,
                                    takingCheckpoint, timedOut, votePayload,
                                    checkpoint, faultsUsed >>

Executor(self) == /\ up[self] /\ ~takingCheckpoint[self]
                     /\ executed[self] < Len(replicas[self])
                  /\ LET k == executed[self] + 1 IN
                       LET target == replicas[self][executed[self] + 1] IN
                         /\ executed' = [executed EXCEPT ![self] = k]
                         /\ IF self # leader
                               THEN /\ currentLease' = [currentLease EXCEPT ![self] = k]
                                    /\ leaseTarget' = [leaseTarget EXCEPT ![self] = target]
                               ELSE /\ TRUE
                                    /\ UNCHANGED << currentLease, leaseTarget >>
                         /\ canCheckpoint' = [canCheckpoint EXCEPT ![self] = self # leader /\ target = self /\ k \notin timedOut]
                  /\ UNCHANGED << up, reachable, leader, log, replicas,
                                  takingCheckpoint, timedOut, votePayload,
                                  checkpoint, faultsUsed >>

CheckpointStarter(self) == /\ up[self] /\ canCheckpoint[self]
                              /\ ~takingCheckpoint[self] /\ self # leader
                           /\ takingCheckpoint' = [takingCheckpoint EXCEPT ![self] = TRUE]
                           /\ UNCHANGED << up, reachable, leader, log,
                                           replicas, executed, currentLease,
                                           leaseTarget, canCheckpoint,
                                           timedOut, votePayload, checkpoint,
                                           faultsUsed >>

CheckpointFinisher(self) == /\ up[self] /\ takingCheckpoint[self] /\ self # leader
                            /\ checkpoint' = (IF checkpoint < executed[self] THEN executed[self] ELSE checkpoint)
                            /\ votePayload' = [votePayload EXCEPT ![self] = executed[self] + 1]
                            /\ takingCheckpoint' = [takingCheckpoint EXCEPT ![self] = FALSE]
                            /\ canCheckpoint' = [canCheckpoint EXCEPT ![self] = FALSE]
                            /\ currentLease' = [currentLease EXCEPT ![self] = 0]
                            /\ leaseTarget' = [leaseTarget EXCEPT ![self] = None]
                            /\ UNCHANGED << up, reachable, leader, log,
                                            replicas, executed, timedOut,
                                            faultsUsed >>

LeaseExpirer(self) == /\ self \in 1..Len(log) /\ self \notin timedOut
                      /\ timedOut' = (timedOut \cup {self})
                      /\ canCheckpoint' = [n \in Node |->
                                            IF currentLease[n] = self THEN FALSE ELSE canCheckpoint[n]]
                      /\ takingCheckpoint' = [n \in Node |->
                                               IF currentLease[n] = self THEN FALSE ELSE takingCheckpoint[n]]
                      /\ UNCHANGED << up, reachable, leader, log, replicas,
                                      executed, currentLease, leaseTarget,
                                      votePayload, checkpoint, faultsUsed >>

Next == (\E self \in Node: Failer(self))
           \/ (\E self \in Node: Recoverer(self))
           \/ (\E self \in Node: LinkBreaker(self))
           \/ (\E self \in Node: LinkRestorer(self))
           \/ (\E self \in Node: Elector(self))
           \/ (\E self \in Node: Issuer(self))
           \/ (\E self \in (Node \X Node): Propagator(self))
           \/ (\E self \in Node: Executor(self))
           \/ (\E self \in Node: CheckpointStarter(self))
           \/ (\E self \in Node: CheckpointFinisher(self))
           \/ (\E self \in 1..MaxLease: LeaseExpirer(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Node : WF_vars(Recoverer(self))
        /\ \A self \in Node : WF_vars(LinkRestorer(self))
        /\ \A self \in Node : WF_vars(Elector(self))
        /\ \A self \in (Node \X Node) : WF_vars(Propagator(self))
        /\ \A self \in Node : WF_vars(Executor(self))
        /\ \A self \in Node : WF_vars(CheckpointStarter(self))
        /\ \A self \in Node : WF_vars(CheckpointFinisher(self))

\* END TRANSLATION

Fail(n) == Failer(n)
Recover(n) == Recoverer(n)
BreakLink(n) == LinkBreaker(n)
RestoreLink(n) == LinkRestorer(n)
Elect(n) == Elector(n)
IssueLease(target) == Issuer(target)
Propagate(src, dst) == Propagator(<<src, dst>>)
Execute(n) == Executor(n)
StartCheckpoint(n) == CheckpointStarter(n)
FinishCheckpoint(n) == CheckpointFinisher(n)
ExpireLease(k) == LeaseExpirer(k)

TypeOK ==
    /\ up \in [Node -> BOOLEAN]
    /\ reachable \in [Node -> BOOLEAN]
    /\ leader \in MaybeNode
    /\ log \in Seq(Node) /\ Len(log) <= MaxLease
    /\ replicas \in [Node -> Seq(Node)]
    /\ executed \in [Node -> 0..MaxLease]
    /\ currentLease \in [Node -> 0..MaxLease]
    /\ leaseTarget \in [Node -> MaybeNode]
    /\ canCheckpoint \in [Node -> BOOLEAN]
    /\ takingCheckpoint \in [Node -> BOOLEAN]
    /\ timedOut \subseteq 1..MaxLease
    /\ votePayload \in [Node -> 0..(MaxLease + 1)]
    /\ checkpoint \in 0..MaxLease
    /\ faultsUsed \in 0..MaxFaults

Safety ==
    /\ TypeOK
    /\ \A n \in Node : Prefix(replicas[n], log)
    /\ \A n \in Node : executed[n] <= Len(replicas[n])
    /\ Cardinality({n \in Node : canCheckpoint[n] \/ takingCheckpoint[n]}) <= 1
    /\ leader \in Node => ~canCheckpoint[leader] /\ ~takingCheckpoint[leader]
    /\ \A n \in Node :
          canCheckpoint[n] =>
            /\ currentLease[n] \in 1..Len(log)
            /\ leaseTarget[n] = n
            /\ currentLease[n] \notin timedOut
    /\ \A n \in Node : takingCheckpoint[n] => canCheckpoint[n]

Liveness ==
    /\ \A n \in Node :
          [](takingCheckpoint[n] => <>~takingCheckpoint[n])
    /\ \A n \in Node :
          [](canCheckpoint[n] =>
              <>(takingCheckpoint[n] \/ ~canCheckpoint[n]))

=============================================================================
