-------------------------------- MODULE Check --------------------------------
EXTENDS Solution

Obs == <<phase, input, ballot, localAcceptedBallot, localAcceptedValue,
         promise, acceptedBallot, acceptedValue, written, readFrom,
         recoveryRead, decision, chosenHistory, inputHistory, online,
         accessible, started>>

HiddenType ==
  /\ phase \in [Proc -> {"recovery", "phase1", "phase2", "done", "crashed"}]
  /\ input \in [Proc -> Value]
  /\ ballot \in [Proc -> 0..MaxBallot]
  /\ localAcceptedBallot \in [Proc -> 0..MaxBallot]
  /\ localAcceptedValue \in [Proc -> Value \cup {None}]
  /\ promise \in [Disk -> [Proc -> 0..MaxBallot]]
  /\ acceptedBallot \in [Disk -> [Proc -> 0..MaxBallot]]
  /\ acceptedValue \in [Disk -> [Proc -> Value \cup {None}]]
  /\ written \in [Proc -> SUBSET Disk]
  /\ readFrom \in [Proc -> [Disk -> SUBSET Proc]]
  /\ recoveryRead \in [Proc -> SUBSET Disk]
  /\ decision \in [Proc -> Value \cup {None}]
  /\ chosenHistory \subseteq Value
  /\ inputHistory \subseteq Value
  /\ online \subseteq Proc
  /\ accessible \in [Proc -> SUBSET Disk]
  /\ started \in 0..MaxOps

HiddenSafety ==
  /\ HiddenType
  /\ \A Q,R \in Quorum : Q \cap R # {}
  /\ Cardinality(chosenHistory) <= 1
  /\ chosenHistory \subseteq inputHistory
  /\ \A d \in Disk,p \in Proc :
       /\ promise[d][p] >= acceptedBallot[d][p]
       /\ (acceptedBallot[d][p] = 0) = (acceptedValue[d][p] = None)
       /\ promise[d][p] # 0 =>
            (IF promise[d][p] % 2 = 1 THEN p = FirstProc ELSE p = SecondProc)
       /\ acceptedBallot[d][p] # 0 =>
            (IF acceptedBallot[d][p] % 2 = 1 THEN p = FirstProc ELSE p = SecondProc)
  /\ \A p \in Proc :
       /\ localAcceptedBallot[p] <= ballot[p]
       /\ (localAcceptedBallot[p] = 0) = (localAcceptedValue[p] = None)

HiddenLiveness ==
  \A p \in Proc :
    (phase[p] = "phase2"
      /\ \E Q \in Quorum :
           Q \subseteq {d \in written[p] : readFrom[p][d] = Proc \ {p}})
      ~> (decision[p] # None \/ phase[p] # "phase2")

HiddenRequiredFairness ==
  /\ \A p \in Proc,d \in Disk :
       WF_Obs(RecoveryRead(p,d)) /\ WF_Obs(WriteBlock(p,d))
  /\ \A p \in Proc,b \in 1..MaxBallot :
       WF_Obs(FinishRecovery(p,b)) /\ WF_Obs(StartBallot(p,b))
  /\ \A p,q \in Proc,d \in Disk : WF_Obs(ReadBlock(p,d,q))
  /\ \A p,q \in Proc,d \in Disk,b \in 1..MaxBallot :
       WF_Obs(RestartAfterConflict(p,d,q,b))
  /\ \A p \in Proc : WF_Obs(FinishPhase1(p)) /\ WF_Obs(FinishPhase2(p))

NoFairSpec == Init /\ [][Next]_Obs

NoFinishFairness ==
  /\ \A p \in Proc,d \in Disk :
       WF_Obs(RecoveryRead(p,d)) /\ WF_Obs(WriteBlock(p,d))
  /\ \A p \in Proc,b \in 1..MaxBallot :
       WF_Obs(FinishRecovery(p,b)) /\ WF_Obs(StartBallot(p,b))
  /\ \A p,q \in Proc,d \in Disk : WF_Obs(ReadBlock(p,d,q))
  /\ \A p,q \in Proc,d \in Disk,b \in 1..MaxBallot :
       WF_Obs(RestartAfterConflict(p,d,q,b))
  /\ \A p \in Proc : WF_Obs(FinishPhase1(p))
NoFinishFairSpec == Init /\ [][Next]_Obs /\ NoFinishFairness

CoreNext ==
  \/ \E p \in Proc,d \in Disk : RecoveryRead(p,d) \/ WriteBlock(p,d)
  \/ \E p \in Proc,b \in 1..MaxBallot :
       FinishRecovery(p,b) \/ StartBallot(p,b)
  \/ \E p,q \in Proc,d \in Disk : ReadBlock(p,d,q)
  \/ \E p,q \in Proc,d \in Disk,b \in 1..MaxBallot :
       RestartAfterConflict(p,d,q,b)
  \/ \E p \in Proc : FinishPhase1(p) \/ FinishPhase2(p)
StableSpec == Init /\ [][CoreNext]_Obs /\ HiddenRequiredFairness
StableLeaderProgress == <>(chosenHistory # {})

NoRecoveryRead == \A p \in Proc : recoveryRead[p] = {}
NoPhase1 == \A p \in Proc : phase[p] # "phase1"
NoWritten == \A p \in Proc : written[p] = {}
NoRead == \A p \in Proc,d \in Disk : readFrom[p][d] = {}
NoPhase2 == \A p \in Proc : phase[p] # "phase2"
NoDecision == chosenHistory = {}
NoCrashed == \A p \in Proc : phase[p] # "crashed"
NoAccessLoss == \A p \in Proc : accessible[p] = Disk
NoVoluntaryRestart == started <= 1
NoConflictRestart ==
  \A p \in Proc : ballot[p] <= (IF p = FirstProc THEN 1 ELSE 2)
NoRecoveredMaxBal ==
  ~ \E p \in Proc :
      /\ phase[p] = "phase1"
      /\ started = 2
      /\ localAcceptedBallot[p] = 1
      /\ \E d,e \in Disk :
           acceptedBallot[d][p] = 0 /\ acceptedBallot[e][p] = 1

=============================================================================
