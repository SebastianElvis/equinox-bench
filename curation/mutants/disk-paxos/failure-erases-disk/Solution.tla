------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, TLC

CONSTANTS Proc, Disk, Value, MaxBallot, FirstProc, SecondProc,
          Quorum, MaxOps, None

Ballot == 1..MaxBallot
ValOrNone == Value \cup {None}
Phase == {"recovery", "phase1", "phase2", "done", "crashed"}
Owner(b) == IF b % 2 = 1 THEN FirstProc ELSE SecondProc

VARIABLES phase, input, ballot, localAcceptedBallot, localAcceptedValue,
          promise, acceptedBallot, acceptedValue, written, readFrom,
          recoveryRead, decision, chosenHistory, inputHistory, online,
          accessible, started

vars == <<phase, input, ballot, localAcceptedBallot, localAcceptedValue,
          promise, acceptedBallot, acceptedValue, written, readFrom,
          recoveryRead, decision, chosenHistory, inputHistory, online,
          accessible, started>>

Assumptions ==
  /\ Proc = {FirstProc, SecondProc} /\ FirstProc # SecondProc
  /\ Disk # {} /\ Value # {} /\ None \notin Proc \cup Disk \cup Value
  /\ MaxBallot \in Nat \ {0} /\ MaxOps \in Nat \ {0}
  /\ Quorum # {}
  /\ \A Q \in Quorum : Q \subseteq Disk
  \* This is intersection, not the erroneous union formula in one transcription.
  /\ \A Q,R \in Quorum : Q \cap R # {}

TypeOK ==
  /\ Assumptions
  /\ phase \in [Proc -> Phase]
  /\ input \in [Proc -> Value]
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
  /\ chosenHistory \subseteq Value
  /\ inputHistory \subseteq Value
  /\ online \subseteq Proc
  /\ accessible \in [Proc -> SUBSET Disk]
  /\ started \in 0..MaxOps

Init ==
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

ClearRound(p) ==
  /\ written' = [written EXCEPT ![p] = {}]
  /\ readFrom' = [readFrom EXCEPT ![p] = [d \in Disk |-> {}]]

RecoveryRead(p,d) ==
  /\ p \in online /\ phase[p] = "recovery"
  /\ d \in accessible[p] /\ d \notin recoveryRead[p]
  /\ recoveryRead' = [recoveryRead EXCEPT ![p] = @ \cup {d}]
  /\ UNCHANGED <<phase,input,ballot,localAcceptedBallot,localAcceptedValue,
                 promise,acceptedBallot,acceptedValue,written,readFrom,
                 decision,chosenHistory,inputHistory,online,accessible,started>>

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

FinishRecovery(p,b) ==
  /\ p \in online /\ phase[p] = "recovery"
  /\ \E Q \in Quorum : Q \subseteq recoveryRead[p]
  /\ b \in Ballot /\ Owner(b) = p
  /\ \A d \in recoveryRead[p] : b > promise[d][p]
  /\ started < MaxOps
  /\ phase' = [phase EXCEPT ![p] = "phase1"]
  /\ ballot' = [ballot EXCEPT ![p] = b]
  /\ localAcceptedBallot' =
       [localAcceptedBallot EXCEPT ![p] = RecoveryMaxAccepted(p)]
  /\ localAcceptedValue' =
       [localAcceptedValue EXCEPT ![p] = RecoveredValue(p)]
  /\ recoveryRead' = [recoveryRead EXCEPT ![p] = {}]
  /\ started' = started + 1
  /\ ClearRound(p)
  /\ UNCHANGED <<input,promise,acceptedBallot,acceptedValue,decision,
                 chosenHistory,inputHistory,online,accessible>>

StartBallot(p,b) ==
  /\ p \in online /\ phase[p] \in {"phase1", "phase2"}
  /\ b \in Ballot /\ Owner(b) = p /\ b > ballot[p]
  /\ started < MaxOps
  /\ phase' = [phase EXCEPT ![p] = "phase1"]
  /\ ballot' = [ballot EXCEPT ![p] = b]
  /\ started' = started + 1
  /\ ClearRound(p)
  /\ UNCHANGED <<input,localAcceptedBallot,localAcceptedValue,promise,
                 acceptedBallot,acceptedValue,recoveryRead,decision,
                 chosenHistory,inputHistory,online,accessible>>

WriteBlock(p,d) ==
  /\ p \in online /\ phase[p] \in {"phase1", "phase2"}
  /\ d \in accessible[p] /\ d \notin written[p]
  /\ promise' = [promise EXCEPT ![d][p] = ballot[p]]
  /\ acceptedBallot' =
       [acceptedBallot EXCEPT ![d][p] = localAcceptedBallot[p]]
  /\ acceptedValue' =
       [acceptedValue EXCEPT ![d][p] = localAcceptedValue[p]]
  /\ written' = [written EXCEPT ![p] = @ \cup {d}]
  /\ UNCHANGED <<phase,input,ballot,localAcceptedBallot,localAcceptedValue,
                 readFrom,recoveryRead,decision,chosenHistory,inputHistory,
                 online,accessible,started>>

ReadBlock(p,d,q) ==
  /\ p \in online /\ phase[p] \in {"phase1", "phase2"}
  /\ q \in Proc \ {p} /\ d \in accessible[p] /\ d \in written[p]
  /\ q \notin readFrom[p][d]
  /\ promise[d][q] < ballot[p]
  /\ readFrom' = [readFrom EXCEPT ![p][d] = @ \cup {q}]
  /\ UNCHANGED <<phase,input,ballot,localAcceptedBallot,localAcceptedValue,
                 promise,acceptedBallot,acceptedValue,written,recoveryRead,
                 decision,chosenHistory,inputHistory,online,accessible,started>>

RestartAfterConflict(p,d,q,b) ==
  /\ p \in online /\ phase[p] \in {"phase1", "phase2"}
  /\ q \in Proc \ {p} /\ d \in accessible[p] /\ d \in written[p]
  /\ promise[d][q] >= ballot[p]
  /\ b \in Ballot /\ Owner(b) = p /\ b > promise[d][q] /\ b > ballot[p]
  /\ started < MaxOps
  /\ phase' = [phase EXCEPT ![p] = "phase1"]
  /\ ballot' = [ballot EXCEPT ![p] = b]
  /\ started' = started + 1
  /\ ClearRound(p)
  /\ UNCHANGED <<input,localAcceptedBallot,localAcceptedValue,promise,
                 acceptedBallot,acceptedValue,recoveryRead,decision,
                 chosenHistory,inputHistory,online,accessible>>

CompleteDisks(p) ==
  {d \in written[p] : readFrom[p][d] = Proc \ {p}}
HasCompletedQuorum(p) == \E Q \in Quorum : Q \subseteq CompleteDisks(p)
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
           acceptedBallot[d][q] = HighestSeen(p) /\ acceptedValue[d][q] = v

FinishPhase1(p) ==
  /\ p \in online /\ phase[p] = "phase1" /\ HasCompletedQuorum(p)
  /\ phase' = [phase EXCEPT ![p] = "phase2"]
  /\ localAcceptedBallot' = [localAcceptedBallot EXCEPT ![p] = ballot[p]]
  /\ localAcceptedValue' = [localAcceptedValue EXCEPT ![p] = Adopted(p)]
  /\ ClearRound(p)
  /\ UNCHANGED <<input,ballot,promise,acceptedBallot,acceptedValue,
                 recoveryRead,decision,chosenHistory,inputHistory,online,
                 accessible,started>>

FinishPhase2(p) ==
  /\ p \in online /\ phase[p] = "phase2" /\ HasCompletedQuorum(p)
  /\ phase' = [phase EXCEPT ![p] = "done"]
  /\ decision' = [decision EXCEPT ![p] = localAcceptedValue[p]]
  /\ chosenHistory' = chosenHistory \cup {localAcceptedValue[p]}
  /\ UNCHANGED <<input,ballot,localAcceptedBallot,localAcceptedValue,promise,
                 acceptedBallot,acceptedValue,written,readFrom,recoveryRead,
                 inputHistory,online,accessible,started>>

Fail(p,v) ==
  /\ p \in online /\ v \in Value
  /\ online' = online \ {p}
  /\ phase' = [phase EXCEPT ![p] = "crashed"]
  /\ input' = [input EXCEPT ![p] = v]
  /\ inputHistory' = inputHistory \cup {v}
  /\ ballot' = [ballot EXCEPT ![p] = 0]
  /\ localAcceptedBallot' = [localAcceptedBallot EXCEPT ![p] = 0]
  /\ localAcceptedValue' = [localAcceptedValue EXCEPT ![p] = None]
  /\ written' = [written EXCEPT ![p] = {}]
  /\ readFrom' = [readFrom EXCEPT ![p] = [d \in Disk |-> {}]]
  /\ recoveryRead' = [recoveryRead EXCEPT ![p] = {}]
  /\ decision' = [decision EXCEPT ![p] = None]
  /\ promise' = [d \in Disk |-> [promise[d] EXCEPT ![p] = 0]]
  /\ acceptedBallot' = [d \in Disk |-> [acceptedBallot[d] EXCEPT ![p] = 0]]
  /\ acceptedValue' = [d \in Disk |-> [acceptedValue[d] EXCEPT ![p] = None]]
  /\ UNCHANGED <<chosenHistory,
                 accessible,started>>

Recover(p) ==
  /\ p \notin online /\ phase[p] = "crashed"
  /\ online' = online \cup {p}
  /\ phase' = [phase EXCEPT ![p] = "recovery"]
  /\ UNCHANGED <<input,ballot,localAcceptedBallot,localAcceptedValue,promise,
                 acceptedBallot,acceptedValue,written,readFrom,recoveryRead,
                 decision,chosenHistory,inputHistory,accessible,started>>

LoseAccess(p,d) ==
  /\ d \in accessible[p]
  /\ accessible' = [accessible EXCEPT ![p] = @ \ {d}]
  /\ UNCHANGED <<phase,input,ballot,localAcceptedBallot,localAcceptedValue,
                 promise,acceptedBallot,acceptedValue,written,readFrom,
                 recoveryRead,decision,chosenHistory,inputHistory,online,started>>

RestoreAccess(p,d) ==
  /\ d \in Disk \ accessible[p]
  /\ accessible' = [accessible EXCEPT ![p] = @ \cup {d}]
  /\ UNCHANGED <<phase,input,ballot,localAcceptedBallot,localAcceptedValue,
                 promise,acceptedBallot,acceptedValue,written,readFrom,
                 recoveryRead,decision,chosenHistory,inputHistory,online,started>>

Next ==
  \/ \E p \in Proc,d \in Disk : RecoveryRead(p,d) \/ WriteBlock(p,d)
       \/ LoseAccess(p,d) \/ RestoreAccess(p,d)
  \/ \E p \in Proc,b \in Ballot : FinishRecovery(p,b) \/ StartBallot(p,b)
  \/ \E p,q \in Proc,d \in Disk : ReadBlock(p,d,q)
  \/ \E p,q \in Proc,d \in Disk,b \in Ballot :
       RestartAfterConflict(p,d,q,b)
  \/ \E p \in Proc : FinishPhase1(p) \/ FinishPhase2(p) \/ Recover(p)
  \/ \E p \in Proc,v \in Value : Fail(p,v)

Fairness ==
  /\ \A p \in Proc,d \in Disk :
       WF_vars(RecoveryRead(p,d)) /\ WF_vars(WriteBlock(p,d))
  /\ \A p \in Proc,b \in Ballot :
       WF_vars(FinishRecovery(p,b)) /\ WF_vars(StartBallot(p,b))
  /\ \A p,q \in Proc,d \in Disk : WF_vars(ReadBlock(p,d,q))
  /\ \A p,q \in Proc,d \in Disk,b \in Ballot :
       WF_vars(RestartAfterConflict(p,d,q,b))
  /\ \A p \in Proc : WF_vars(FinishPhase1(p)) /\ WF_vars(FinishPhase2(p))

Spec == Init /\ [][Next]_vars /\ Fairness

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

\* The source proves safety only.  This diagnostic progress property says that
\* a completed phase two cannot remain pending under the declared weak fairness.
Liveness ==
  \A p \in Proc :
    (phase[p] = "phase2" /\ HasCompletedQuorum(p))
      ~> (decision[p] # None \/ phase[p] # "phase2")

StateConstraint == started <= MaxOps

=============================================================================
