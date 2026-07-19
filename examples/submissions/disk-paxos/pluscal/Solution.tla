------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, TLC

CONSTANTS Proc, Disk, Value, MaxBallot, FirstProc, SecondProc,
          Quorum, MaxOps, None

Ballot == 1..MaxBallot
ValOrNone == Value \cup {None}
Phase == {"recovery", "phase1", "phase2", "done", "crashed"}
Owner(b) == IF b % 2 = 1 THEN FirstProc ELSE SecondProc

(* --algorithm DiskPaxos {
variables
  phase = [p \in Proc |-> "recovery"],
  input \in [Proc -> Value],
  ballot = [p \in Proc |-> 0],
  localAcceptedBallot = [p \in Proc |-> 0],
  localAcceptedValue = [p \in Proc |-> None],
  promise = [d \in Disk |-> [p \in Proc |-> 0]],
  acceptedBallot = [d \in Disk |-> [p \in Proc |-> 0]],
  acceptedValue = [d \in Disk |-> [p \in Proc |-> None]],
  written = [p \in Proc |-> {}],
  readFrom = [p \in Proc |-> [d \in Disk |-> {}]],
  recoveryRead = [p \in Proc |-> {}],
  decision = [p \in Proc |-> None],
  chosenHistory = {},
  inputHistory = {input[p] : p \in Proc},
  online = Proc,
  accessible = [p \in Proc |-> Disk],
  started = 0;

define {
  RecoveryMaxAccepted(p) ==
    IF recoveryRead[p] = {} THEN 0
    ELSE CHOOSE b \in {acceptedBallot[d][p] : d \in recoveryRead[p]} :
           \A d \in recoveryRead[p] : b >= acceptedBallot[d][p]
  RecoveredValue(p) ==
    IF RecoveryMaxAccepted(p) = 0 THEN None
    ELSE CHOOSE v \in Value :
           \E d \in recoveryRead[p] :
             acceptedBallot[d][p] = RecoveryMaxAccepted(p)
             /\ acceptedValue[d][p] = v
  CompleteDisks(p) ==
    {d \in written[p] : readFrom[p][d] = Proc \ {p}}
  HasCompletedQuorum(p) ==
    \E Q \in Quorum : Q \subseteq CompleteDisks(p)
  SeenAcceptedBallots(p) ==
    {acceptedBallot[d][q] : d \in CompleteDisks(p), q \in Proc}
  HighestSeen(p) ==
    IF SeenAcceptedBallots(p) = {} THEN 0
    ELSE CHOOSE b \in SeenAcceptedBallots(p) :
           \A c \in SeenAcceptedBallots(p) : b >= c
  Adopted(p) ==
    IF HighestSeen(p) = 0 THEN input[p]
    ELSE CHOOSE v \in Value :
           \E d \in CompleteDisks(p), q \in Proc :
             acceptedBallot[d][q] = HighestSeen(p)
             /\ acceptedValue[d][q] = v
}

fair process (RecoveryReader \in
  {<<"rr", p, d>> : p \in Proc, d \in Disk}) {
CRecoveryRead:
  await self[2] \in online /\ phase[self[2]] = "recovery"
        /\ self[3] \in accessible[self[2]]
        /\ self[3] \notin recoveryRead[self[2]];
  recoveryRead[self[2]] :=
    recoveryRead[self[2]] \cup {self[3]};
  goto CRecoveryRead;
}

fair process (RecoveryFinisher \in
  {<<"rf", p, b>> : p \in Proc, b \in Ballot}) {
CFinishRecovery:
  await self[2] \in online /\ phase[self[2]] = "recovery"
        /\ \E Q \in Quorum : Q \subseteq recoveryRead[self[2]]
        /\ Owner(self[3]) = self[2]
        /\ \A d \in recoveryRead[self[2]] :
             self[3] > promise[d][self[2]]
        /\ started < MaxOps;
  localAcceptedValue[self[2]] := RecoveredValue(self[2]);
  localAcceptedBallot[self[2]] := RecoveryMaxAccepted(self[2]);
  phase[self[2]] := "phase1";
  ballot[self[2]] := self[3];
  recoveryRead[self[2]] := {};
  written[self[2]] := {};
  readFrom[self[2]] := [d \in Disk |-> {}];
  started := started + 1;
  goto CFinishRecovery;
}

fair process (Starter \in
  {<<"sb", p, b>> : p \in Proc, b \in Ballot}) {
CStartBallot:
  await self[2] \in online
        /\ phase[self[2]] \in {"phase1", "phase2"}
        /\ Owner(self[3]) = self[2] /\ self[3] > ballot[self[2]]
        /\ started < MaxOps;
  phase[self[2]] := "phase1";
  ballot[self[2]] := self[3];
  written[self[2]] := {};
  readFrom[self[2]] := [d \in Disk |-> {}];
  started := started + 1;
  goto CStartBallot;
}

fair process (Writer \in
  {<<"wr", p, d>> : p \in Proc, d \in Disk}) {
CWriteBlock:
  await self[2] \in online
        /\ phase[self[2]] \in {"phase1", "phase2"}
        /\ self[3] \in accessible[self[2]]
        /\ self[3] \notin written[self[2]];
  promise[self[3]][self[2]] := ballot[self[2]];
  acceptedBallot[self[3]][self[2]] := localAcceptedBallot[self[2]];
  acceptedValue[self[3]][self[2]] := localAcceptedValue[self[2]];
  written[self[2]] := written[self[2]] \cup {self[3]};
  goto CWriteBlock;
}

fair process (Reader \in
  {<<"rd", p, d, q>> : p \in Proc, d \in Disk, q \in Proc}) {
CReadBlock:
  await self[2] \in online
        /\ phase[self[2]] \in {"phase1", "phase2"}
        /\ self[4] \in Proc \ {self[2]}
        /\ self[3] \in accessible[self[2]]
        /\ self[3] \in written[self[2]]
        /\ self[4] \notin readFrom[self[2]][self[3]]
        /\ promise[self[3]][self[4]] < ballot[self[2]];
  readFrom[self[2]][self[3]] :=
    readFrom[self[2]][self[3]] \cup {self[4]};
  goto CReadBlock;
}

fair process (ConflictRestarter \in
  {<<"cr", p, d, q, b>> :
     p \in Proc, d \in Disk, q \in Proc, b \in Ballot}) {
CRestartAfterConflict:
  await self[2] \in online
        /\ phase[self[2]] \in {"phase1", "phase2"}
        /\ self[4] \in Proc \ {self[2]}
        /\ self[3] \in accessible[self[2]]
        /\ self[3] \in written[self[2]]
        /\ promise[self[3]][self[4]] >= ballot[self[2]]
        /\ Owner(self[5]) = self[2]
        /\ self[5] > promise[self[3]][self[4]]
        /\ self[5] > ballot[self[2]]
        /\ started < MaxOps;
  phase[self[2]] := "phase1";
  ballot[self[2]] := self[5];
  written[self[2]] := {};
  readFrom[self[2]] := [d \in Disk |-> {}];
  started := started + 1;
  goto CRestartAfterConflict;
}

fair process (PhaseOneFinisher \in {<<"f1", p>> : p \in Proc}) {
CFinishPhase1:
  await self[2] \in online /\ phase[self[2]] = "phase1"
        /\ HasCompletedQuorum(self[2]);
  localAcceptedValue[self[2]] := Adopted(self[2]);
  localAcceptedBallot[self[2]] := ballot[self[2]];
  phase[self[2]] := "phase2";
  written[self[2]] := {};
  readFrom[self[2]] := [d \in Disk |-> {}];
  goto CFinishPhase1;
}

fair process (PhaseTwoFinisher \in {<<"f2", p>> : p \in Proc}) {
CFinishPhase2:
  await self[2] \in online /\ phase[self[2]] = "phase2"
        /\ HasCompletedQuorum(self[2]);
  phase[self[2]] := "done";
  decision[self[2]] := localAcceptedValue[self[2]];
  chosenHistory := chosenHistory \cup {localAcceptedValue[self[2]]};
  goto CFinishPhase2;
}

process (Failure \in {<<"fa", p, v>> : p \in Proc, v \in Value}) {
CFail:
  await self[2] \in online;
  online := online \ {self[2]};
  phase[self[2]] := "crashed";
  input[self[2]] := self[3];
  inputHistory := inputHistory \cup {self[3]};
  ballot[self[2]] := 0;
  localAcceptedBallot[self[2]] := 0;
  localAcceptedValue[self[2]] := None;
  written[self[2]] := {};
  readFrom[self[2]] := [d \in Disk |-> {}];
  recoveryRead[self[2]] := {};
  decision[self[2]] := None;
  goto CFail;
}

process (Recoverer \in {<<"re", p>> : p \in Proc}) {
CRecover:
  await self[2] \notin online /\ phase[self[2]] = "crashed";
  online := online \cup {self[2]};
  phase[self[2]] := "recovery";
  goto CRecover;
}

process (AccessLoser \in
  {<<"la", p, d>> : p \in Proc, d \in Disk}) {
CLoseAccess:
  await self[3] \in accessible[self[2]];
  accessible[self[2]] := accessible[self[2]] \ {self[3]};
  goto CLoseAccess;
}

process (AccessRestorer \in
  {<<"ra", p, d>> : p \in Proc, d \in Disk}) {
CRestoreAccess:
  await self[3] \in Disk \ accessible[self[2]];
  accessible[self[2]] := accessible[self[2]] \cup {self[3]};
  goto CRestoreAccess;
}
} *)

\* BEGIN TRANSLATION
VARIABLES phase, input, ballot, localAcceptedBallot, localAcceptedValue, 
          promise, acceptedBallot, acceptedValue, written, readFrom, 
          recoveryRead, decision, chosenHistory, inputHistory, online, 
          accessible, started, pc

(* define statement *)
RecoveryMaxAccepted(p) ==
  IF recoveryRead[p] = {} THEN 0
  ELSE CHOOSE b \in {acceptedBallot[d][p] : d \in recoveryRead[p]} :
         \A d \in recoveryRead[p] : b >= acceptedBallot[d][p]
RecoveredValue(p) ==
  IF RecoveryMaxAccepted(p) = 0 THEN None
  ELSE CHOOSE v \in Value :
         \E d \in recoveryRead[p] :
           acceptedBallot[d][p] = RecoveryMaxAccepted(p)
           /\ acceptedValue[d][p] = v
CompleteDisks(p) ==
  {d \in written[p] : readFrom[p][d] = Proc \ {p}}
HasCompletedQuorum(p) ==
  \E Q \in Quorum : Q \subseteq CompleteDisks(p)
SeenAcceptedBallots(p) ==
  {acceptedBallot[d][q] : d \in CompleteDisks(p), q \in Proc}
HighestSeen(p) ==
  IF SeenAcceptedBallots(p) = {} THEN 0
  ELSE CHOOSE b \in SeenAcceptedBallots(p) :
         \A c \in SeenAcceptedBallots(p) : b >= c
Adopted(p) ==
  IF HighestSeen(p) = 0 THEN input[p]
  ELSE CHOOSE v \in Value :
         \E d \in CompleteDisks(p), q \in Proc :
           acceptedBallot[d][q] = HighestSeen(p)
           /\ acceptedValue[d][q] = v


vars == << phase, input, ballot, localAcceptedBallot, localAcceptedValue, 
           promise, acceptedBallot, acceptedValue, written, readFrom, 
           recoveryRead, decision, chosenHistory, inputHistory, online, 
           accessible, started, pc >>

ProcSet == ({<<"rr", p, d>> : p \in Proc, d \in Disk}) \cup ({<<"rf", p, b>> : p \in Proc, b \in Ballot}) \cup ({<<"sb", p, b>> : p \in Proc, b \in Ballot}) \cup ({<<"wr", p, d>> : p \in Proc, d \in Disk}) \cup ({<<"rd", p, d, q>> : p \in Proc, d \in Disk, q \in Proc}) \cup ({<<"cr", p, d, q, b>> :
                                                                                                                                                                                                                                                                                       p \in Proc, d \in Disk, q \in Proc, b \in Ballot}) \cup ({<<"f1", p>> : p \in Proc}) \cup ({<<"f2", p>> : p \in Proc}) \cup ({<<"fa", p, v>> : p \in Proc, v \in Value}) \cup ({<<"re", p>> : p \in Proc}) \cup ({<<"la", p, d>> : p \in Proc, d \in Disk}) \cup ({<<"ra", p, d>> : p \in Proc, d \in Disk})

Init == (* Global variables *)
        /\ phase = [p \in Proc |-> "recovery"]
        /\ input \in [Proc -> Value]
        /\ ballot = [p \in Proc |-> 0]
        /\ localAcceptedBallot = [p \in Proc |-> 0]
        /\ localAcceptedValue = [p \in Proc |-> None]
        /\ promise = [d \in Disk |-> [p \in Proc |-> 0]]
        /\ acceptedBallot = [d \in Disk |-> [p \in Proc |-> 0]]
        /\ acceptedValue = [d \in Disk |-> [p \in Proc |-> None]]
        /\ written = [p \in Proc |-> {}]
        /\ readFrom = [p \in Proc |-> [d \in Disk |-> {}]]
        /\ recoveryRead = [p \in Proc |-> {}]
        /\ decision = [p \in Proc |-> None]
        /\ chosenHistory = {}
        /\ inputHistory = {input[p] : p \in Proc}
        /\ online = Proc
        /\ accessible = [p \in Proc |-> Disk]
        /\ started = 0
        /\ pc = [self \in ProcSet |-> CASE self \in {<<"rr", p, d>> : p \in Proc, d \in Disk} -> "CRecoveryRead"
                                        [] self \in {<<"rf", p, b>> : p \in Proc, b \in Ballot} -> "CFinishRecovery"
                                        [] self \in {<<"sb", p, b>> : p \in Proc, b \in Ballot} -> "CStartBallot"
                                        [] self \in {<<"wr", p, d>> : p \in Proc, d \in Disk} -> "CWriteBlock"
                                        [] self \in {<<"rd", p, d, q>> : p \in Proc, d \in Disk, q \in Proc} -> "CReadBlock"
                                        [] self \in {<<"cr", p, d, q, b>> :
                                                       p \in Proc, d \in Disk, q \in Proc, b \in Ballot} -> "CRestartAfterConflict"
                                        [] self \in {<<"f1", p>> : p \in Proc} -> "CFinishPhase1"
                                        [] self \in {<<"f2", p>> : p \in Proc} -> "CFinishPhase2"
                                        [] self \in {<<"fa", p, v>> : p \in Proc, v \in Value} -> "CFail"
                                        [] self \in {<<"re", p>> : p \in Proc} -> "CRecover"
                                        [] self \in {<<"la", p, d>> : p \in Proc, d \in Disk} -> "CLoseAccess"
                                        [] self \in {<<"ra", p, d>> : p \in Proc, d \in Disk} -> "CRestoreAccess"]

CRecoveryRead(self) == /\ pc[self] = "CRecoveryRead"
                       /\ self[2] \in online /\ phase[self[2]] = "recovery"
                          /\ self[3] \in accessible[self[2]]
                          /\ self[3] \notin recoveryRead[self[2]]
                       /\ recoveryRead' = [recoveryRead EXCEPT ![self[2]] = recoveryRead[self[2]] \cup {self[3]}]
                       /\ pc' = [pc EXCEPT ![self] = "CRecoveryRead"]
                       /\ UNCHANGED << phase, input, ballot, 
                                       localAcceptedBallot, localAcceptedValue, 
                                       promise, acceptedBallot, acceptedValue, 
                                       written, readFrom, decision, 
                                       chosenHistory, inputHistory, online, 
                                       accessible, started >>

RecoveryReader(self) == CRecoveryRead(self)

CFinishRecovery(self) == /\ pc[self] = "CFinishRecovery"
                         /\ self[2] \in online /\ phase[self[2]] = "recovery"
                            /\ \E Q \in Quorum : Q \subseteq recoveryRead[self[2]]
                            /\ Owner(self[3]) = self[2]
                            /\ \A d \in recoveryRead[self[2]] :
                                 self[3] > promise[d][self[2]]
                            /\ started < MaxOps
                         /\ localAcceptedValue' = [localAcceptedValue EXCEPT ![self[2]] = RecoveredValue(self[2])]
                         /\ localAcceptedBallot' = [localAcceptedBallot EXCEPT ![self[2]] = RecoveryMaxAccepted(self[2])]
                         /\ phase' = [phase EXCEPT ![self[2]] = "phase1"]
                         /\ ballot' = [ballot EXCEPT ![self[2]] = self[3]]
                         /\ recoveryRead' = [recoveryRead EXCEPT ![self[2]] = {}]
                         /\ written' = [written EXCEPT ![self[2]] = {}]
                         /\ readFrom' = [readFrom EXCEPT ![self[2]] = [d \in Disk |-> {}]]
                         /\ started' = started + 1
                         /\ pc' = [pc EXCEPT ![self] = "CFinishRecovery"]
                         /\ UNCHANGED << input, promise, acceptedBallot, 
                                         acceptedValue, decision, 
                                         chosenHistory, inputHistory, online, 
                                         accessible >>

RecoveryFinisher(self) == CFinishRecovery(self)

CStartBallot(self) == /\ pc[self] = "CStartBallot"
                      /\ self[2] \in online
                         /\ phase[self[2]] \in {"phase1", "phase2"}
                         /\ Owner(self[3]) = self[2] /\ self[3] > ballot[self[2]]
                         /\ started < MaxOps
                      /\ phase' = [phase EXCEPT ![self[2]] = "phase1"]
                      /\ ballot' = [ballot EXCEPT ![self[2]] = self[3]]
                      /\ written' = [written EXCEPT ![self[2]] = {}]
                      /\ readFrom' = [readFrom EXCEPT ![self[2]] = [d \in Disk |-> {}]]
                      /\ started' = started + 1
                      /\ pc' = [pc EXCEPT ![self] = "CStartBallot"]
                      /\ UNCHANGED << input, localAcceptedBallot, 
                                      localAcceptedValue, promise, 
                                      acceptedBallot, acceptedValue, 
                                      recoveryRead, decision, chosenHistory, 
                                      inputHistory, online, accessible >>

Starter(self) == CStartBallot(self)

CWriteBlock(self) == /\ pc[self] = "CWriteBlock"
                     /\ self[2] \in online
                        /\ phase[self[2]] \in {"phase1", "phase2"}
                        /\ self[3] \in accessible[self[2]]
                        /\ self[3] \notin written[self[2]]
                     /\ promise' = [promise EXCEPT ![self[3]][self[2]] = ballot[self[2]]]
                     /\ acceptedBallot' = [acceptedBallot EXCEPT ![self[3]][self[2]] = localAcceptedBallot[self[2]]]
                     /\ acceptedValue' = [acceptedValue EXCEPT ![self[3]][self[2]] = localAcceptedValue[self[2]]]
                     /\ written' = [written EXCEPT ![self[2]] = written[self[2]] \cup {self[3]}]
                     /\ pc' = [pc EXCEPT ![self] = "CWriteBlock"]
                     /\ UNCHANGED << phase, input, ballot, localAcceptedBallot, 
                                     localAcceptedValue, readFrom, 
                                     recoveryRead, decision, chosenHistory, 
                                     inputHistory, online, accessible, started >>

Writer(self) == CWriteBlock(self)

CReadBlock(self) == /\ pc[self] = "CReadBlock"
                    /\ self[2] \in online
                       /\ phase[self[2]] \in {"phase1", "phase2"}
                       /\ self[4] \in Proc \ {self[2]}
                       /\ self[3] \in accessible[self[2]]
                       /\ self[3] \in written[self[2]]
                       /\ self[4] \notin readFrom[self[2]][self[3]]
                       /\ promise[self[3]][self[4]] < ballot[self[2]]
                    /\ readFrom' = [readFrom EXCEPT ![self[2]][self[3]] = readFrom[self[2]][self[3]] \cup {self[4]}]
                    /\ pc' = [pc EXCEPT ![self] = "CReadBlock"]
                    /\ UNCHANGED << phase, input, ballot, localAcceptedBallot, 
                                    localAcceptedValue, promise, 
                                    acceptedBallot, acceptedValue, written, 
                                    recoveryRead, decision, chosenHistory, 
                                    inputHistory, online, accessible, started >>

Reader(self) == CReadBlock(self)

CRestartAfterConflict(self) == /\ pc[self] = "CRestartAfterConflict"
                               /\ self[2] \in online
                                  /\ phase[self[2]] \in {"phase1", "phase2"}
                                  /\ self[4] \in Proc \ {self[2]}
                                  /\ self[3] \in accessible[self[2]]
                                  /\ self[3] \in written[self[2]]
                                  /\ promise[self[3]][self[4]] >= ballot[self[2]]
                                  /\ Owner(self[5]) = self[2]
                                  /\ self[5] > promise[self[3]][self[4]]
                                  /\ self[5] > ballot[self[2]]
                                  /\ started < MaxOps
                               /\ phase' = [phase EXCEPT ![self[2]] = "phase1"]
                               /\ ballot' = [ballot EXCEPT ![self[2]] = self[5]]
                               /\ written' = [written EXCEPT ![self[2]] = {}]
                               /\ readFrom' = [readFrom EXCEPT ![self[2]] = [d \in Disk |-> {}]]
                               /\ started' = started + 1
                               /\ pc' = [pc EXCEPT ![self] = "CRestartAfterConflict"]
                               /\ UNCHANGED << input, localAcceptedBallot, 
                                               localAcceptedValue, promise, 
                                               acceptedBallot, acceptedValue, 
                                               recoveryRead, decision, 
                                               chosenHistory, inputHistory, 
                                               online, accessible >>

ConflictRestarter(self) == CRestartAfterConflict(self)

CFinishPhase1(self) == /\ pc[self] = "CFinishPhase1"
                       /\ self[2] \in online /\ phase[self[2]] = "phase1"
                          /\ HasCompletedQuorum(self[2])
                       /\ localAcceptedValue' = [localAcceptedValue EXCEPT ![self[2]] = Adopted(self[2])]
                       /\ localAcceptedBallot' = [localAcceptedBallot EXCEPT ![self[2]] = ballot[self[2]]]
                       /\ phase' = [phase EXCEPT ![self[2]] = "phase2"]
                       /\ written' = [written EXCEPT ![self[2]] = {}]
                       /\ readFrom' = [readFrom EXCEPT ![self[2]] = [d \in Disk |-> {}]]
                       /\ pc' = [pc EXCEPT ![self] = "CFinishPhase1"]
                       /\ UNCHANGED << input, ballot, promise, acceptedBallot, 
                                       acceptedValue, recoveryRead, decision, 
                                       chosenHistory, inputHistory, online, 
                                       accessible, started >>

PhaseOneFinisher(self) == CFinishPhase1(self)

CFinishPhase2(self) == /\ pc[self] = "CFinishPhase2"
                       /\ self[2] \in online /\ phase[self[2]] = "phase2"
                          /\ HasCompletedQuorum(self[2])
                       /\ phase' = [phase EXCEPT ![self[2]] = "done"]
                       /\ decision' = [decision EXCEPT ![self[2]] = localAcceptedValue[self[2]]]
                       /\ chosenHistory' = (chosenHistory \cup {localAcceptedValue[self[2]]})
                       /\ pc' = [pc EXCEPT ![self] = "CFinishPhase2"]
                       /\ UNCHANGED << input, ballot, localAcceptedBallot, 
                                       localAcceptedValue, promise, 
                                       acceptedBallot, acceptedValue, written, 
                                       readFrom, recoveryRead, inputHistory, 
                                       online, accessible, started >>

PhaseTwoFinisher(self) == CFinishPhase2(self)

CFail(self) == /\ pc[self] = "CFail"
               /\ self[2] \in online
               /\ online' = online \ {self[2]}
               /\ phase' = [phase EXCEPT ![self[2]] = "crashed"]
               /\ input' = [input EXCEPT ![self[2]] = self[3]]
               /\ inputHistory' = (inputHistory \cup {self[3]})
               /\ ballot' = [ballot EXCEPT ![self[2]] = 0]
               /\ localAcceptedBallot' = [localAcceptedBallot EXCEPT ![self[2]] = 0]
               /\ localAcceptedValue' = [localAcceptedValue EXCEPT ![self[2]] = None]
               /\ written' = [written EXCEPT ![self[2]] = {}]
               /\ readFrom' = [readFrom EXCEPT ![self[2]] = [d \in Disk |-> {}]]
               /\ recoveryRead' = [recoveryRead EXCEPT ![self[2]] = {}]
               /\ decision' = [decision EXCEPT ![self[2]] = None]
               /\ pc' = [pc EXCEPT ![self] = "CFail"]
               /\ UNCHANGED << promise, acceptedBallot, acceptedValue, 
                               chosenHistory, accessible, started >>

Failure(self) == CFail(self)

CRecover(self) == /\ pc[self] = "CRecover"
                  /\ self[2] \notin online /\ phase[self[2]] = "crashed"
                  /\ online' = (online \cup {self[2]})
                  /\ phase' = [phase EXCEPT ![self[2]] = "recovery"]
                  /\ pc' = [pc EXCEPT ![self] = "CRecover"]
                  /\ UNCHANGED << input, ballot, localAcceptedBallot, 
                                  localAcceptedValue, promise, acceptedBallot, 
                                  acceptedValue, written, readFrom, 
                                  recoveryRead, decision, chosenHistory, 
                                  inputHistory, accessible, started >>

Recoverer(self) == CRecover(self)

CLoseAccess(self) == /\ pc[self] = "CLoseAccess"
                     /\ self[3] \in accessible[self[2]]
                     /\ accessible' = [accessible EXCEPT ![self[2]] = accessible[self[2]] \ {self[3]}]
                     /\ pc' = [pc EXCEPT ![self] = "CLoseAccess"]
                     /\ UNCHANGED << phase, input, ballot, localAcceptedBallot, 
                                     localAcceptedValue, promise, 
                                     acceptedBallot, acceptedValue, written, 
                                     readFrom, recoveryRead, decision, 
                                     chosenHistory, inputHistory, online, 
                                     started >>

AccessLoser(self) == CLoseAccess(self)

CRestoreAccess(self) == /\ pc[self] = "CRestoreAccess"
                        /\ self[3] \in Disk \ accessible[self[2]]
                        /\ accessible' = [accessible EXCEPT ![self[2]] = accessible[self[2]] \cup {self[3]}]
                        /\ pc' = [pc EXCEPT ![self] = "CRestoreAccess"]
                        /\ UNCHANGED << phase, input, ballot, 
                                        localAcceptedBallot, 
                                        localAcceptedValue, promise, 
                                        acceptedBallot, acceptedValue, written, 
                                        readFrom, recoveryRead, decision, 
                                        chosenHistory, inputHistory, online, 
                                        started >>

AccessRestorer(self) == CRestoreAccess(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == (\E self \in {<<"rr", p, d>> : p \in Proc, d \in Disk}: RecoveryReader(self))
           \/ (\E self \in {<<"rf", p, b>> : p \in Proc, b \in Ballot}: RecoveryFinisher(self))
           \/ (\E self \in {<<"sb", p, b>> : p \in Proc, b \in Ballot}: Starter(self))
           \/ (\E self \in {<<"wr", p, d>> : p \in Proc, d \in Disk}: Writer(self))
           \/ (\E self \in {<<"rd", p, d, q>> : p \in Proc, d \in Disk, q \in Proc}: Reader(self))
           \/ (\E self \in {<<"cr", p, d, q, b>> :
                              p \in Proc, d \in Disk, q \in Proc, b \in Ballot}: ConflictRestarter(self))
           \/ (\E self \in {<<"f1", p>> : p \in Proc}: PhaseOneFinisher(self))
           \/ (\E self \in {<<"f2", p>> : p \in Proc}: PhaseTwoFinisher(self))
           \/ (\E self \in {<<"fa", p, v>> : p \in Proc, v \in Value}: Failure(self))
           \/ (\E self \in {<<"re", p>> : p \in Proc}: Recoverer(self))
           \/ (\E self \in {<<"la", p, d>> : p \in Proc, d \in Disk}: AccessLoser(self))
           \/ (\E self \in {<<"ra", p, d>> : p \in Proc, d \in Disk}: AccessRestorer(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"rr", p, d>> : p \in Proc, d \in Disk} : WF_vars(RecoveryReader(self))
        /\ \A self \in {<<"rf", p, b>> : p \in Proc, b \in Ballot} : WF_vars(RecoveryFinisher(self))
        /\ \A self \in {<<"sb", p, b>> : p \in Proc, b \in Ballot} : WF_vars(Starter(self))
        /\ \A self \in {<<"wr", p, d>> : p \in Proc, d \in Disk} : WF_vars(Writer(self))
        /\ \A self \in {<<"rd", p, d, q>> : p \in Proc, d \in Disk, q \in Proc} : WF_vars(Reader(self))
        /\ \A self \in {<<"cr", p, d, q, b>> :
                          p \in Proc, d \in Disk, q \in Proc, b \in Ballot} : WF_vars(ConflictRestarter(self))
        /\ \A self \in {<<"f1", p>> : p \in Proc} : WF_vars(PhaseOneFinisher(self))
        /\ \A self \in {<<"f2", p>> : p \in Proc} : WF_vars(PhaseTwoFinisher(self))

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION

RecoveryRead(p,d) ==
  /\ p \in Proc /\ d \in Disk
  /\ CRecoveryRead(<<"rr",p,d>>)
FinishRecovery(p,b) ==
  /\ p \in Proc /\ b \in Ballot
  /\ CFinishRecovery(<<"rf",p,b>>)
StartBallot(p,b) ==
  /\ p \in online /\ phase[p] \in {"phase1", "phase2"}
  /\ b \in Ballot /\ Owner(b) = p /\ b > ballot[p]
  /\ started < MaxOps
  /\ phase' = [phase EXCEPT ![p] = "phase1"]
  /\ ballot' = [ballot EXCEPT ![p] = b]
  /\ written' = [written EXCEPT ![p] = {}]
  /\ readFrom' = [readFrom EXCEPT ![p] = [d \in Disk |-> {}]]
  /\ started' = started + 1
  /\ UNCHANGED <<input,localAcceptedBallot,localAcceptedValue,promise,
                 acceptedBallot,acceptedValue,recoveryRead,decision,
                 chosenHistory,inputHistory,online,accessible,pc>>
WriteBlock(p,d) ==
  /\ p \in Proc /\ d \in Disk
  /\ CWriteBlock(<<"wr",p,d>>)
ReadBlock(p,d,q) ==
  /\ p \in Proc /\ d \in Disk /\ q \in Proc
  /\ CReadBlock(<<"rd",p,d,q>>)
RestartAfterConflict(p,d,q,b) ==
  /\ p \in Proc /\ d \in Disk /\ q \in Proc /\ b \in Ballot
  /\ CRestartAfterConflict(<<"cr",p,d,q,b>>)
FinishPhase1(p) ==
  /\ p \in Proc /\ CFinishPhase1(<<"f1",p>>)
FinishPhase2(p) ==
  /\ p \in Proc /\ CFinishPhase2(<<"f2",p>>)
Fail(p,v) ==
  /\ p \in Proc /\ v \in Value /\ CFail(<<"fa",p,v>>)
Recover(p) ==
  /\ p \in Proc /\ CRecover(<<"re",p>>)
LoseAccess(p,d) ==
  /\ p \in Proc /\ d \in Disk /\ CLoseAccess(<<"la",p,d>>)
RestoreAccess(p,d) ==
  /\ p \in Proc /\ d \in Disk /\ CRestoreAccess(<<"ra",p,d>>)

Assumptions ==
  /\ Proc = {FirstProc, SecondProc} /\ FirstProc # SecondProc
  /\ Disk # {} /\ Value # {} /\ None \notin Proc \cup Disk \cup Value
  /\ MaxBallot \in Nat \ {0} /\ MaxOps \in Nat \ {0}
  /\ Quorum # {} /\ \A Q \in Quorum : Q \subseteq Disk
  /\ \A Q,R \in Quorum : Q \cap R # {}

TypeOK ==
  /\ Assumptions
  /\ phase \in [Proc -> Phase] /\ input \in [Proc -> Value]
  /\ ballot \in [Proc -> 0..MaxBallot]
  /\ localAcceptedBallot \in [Proc -> 0..MaxBallot]
  /\ localAcceptedValue \in [Proc -> ValOrNone]
  /\ promise \in [Disk -> [Proc -> 0..MaxBallot]]
  /\ acceptedBallot \in [Disk -> [Proc -> 0..MaxBallot]]
  /\ acceptedValue \in [Disk -> [Proc -> ValOrNone]]
  /\ written \in [Proc -> SUBSET Disk]
  /\ readFrom \in [Proc -> [Disk -> SUBSET Proc]]
  /\ recoveryRead \in [Proc -> SUBSET Disk]
  /\ decision \in [Proc -> ValOrNone]
  /\ chosenHistory \subseteq Value /\ inputHistory \subseteq Value
  /\ online \subseteq Proc /\ accessible \in [Proc -> SUBSET Disk]
  /\ started \in 0..MaxOps

Safety ==
  /\ TypeOK
  /\ Cardinality(chosenHistory) <= 1
  /\ chosenHistory \subseteq inputHistory
  /\ \A d \in Disk,p \in Proc :
       /\ promise[d][p] >= acceptedBallot[d][p]
       /\ (acceptedBallot[d][p] = 0) = (acceptedValue[d][p] = None)
       /\ promise[d][p] # 0 => Owner(promise[d][p]) = p
       /\ acceptedBallot[d][p] # 0 => Owner(acceptedBallot[d][p]) = p
  /\ \A p \in Proc :
       /\ ballot[p] # 0 => Owner(ballot[p]) = p
       /\ localAcceptedBallot[p] <= ballot[p]
       /\ (localAcceptedBallot[p] = 0) = (localAcceptedValue[p] = None)

Liveness ==
  \A p \in Proc :
    (phase[p] = "phase2" /\ HasCompletedQuorum(p))
      ~> (decision[p] # None \/ phase[p] # "phase2")

StateConstraint == started <= MaxOps

=============================================================================
