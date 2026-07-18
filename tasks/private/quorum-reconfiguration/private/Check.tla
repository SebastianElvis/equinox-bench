------------------------------- MODULE Check -------------------------------
EXTENDS Solution

Obs == <<epoch, members, phase, pendingEpoch, pendingMembers,
         requested, proposal, oldAcks, newAcks, up,
         acceptedEpoch, acceptedValue, decided>>

HiddenQuorum(Q, S) ==
    /\ Q \subseteq S
    /\ 2 * Cardinality(Q) > Cardinality(S)

HiddenAgreement ==
    /\ \A i, j \in Node :
         /\ acceptedValue[i] # NoValue
         /\ acceptedValue[j] # NoValue
         /\ acceptedEpoch[i] = acceptedEpoch[j]
         => acceptedValue[i] = acceptedValue[j]
    /\ decided # NoValue =>
         \E Q \in SUBSET members :
           /\ HiddenQuorum(Q, members)
           /\ \A n \in Q : acceptedValue[n] = decided

HiddenPhaseDiscipline ==
    /\ phase = "idle" \/ pendingEpoch = epoch + 1
    /\ phase = "idle" \/ pendingMembers # {}
    /\ phase # "preparing" \/ proposal = NoValue
    /\ phase # "writing" \/ proposal \in Value
    /\ phase = "idle" \/ oldAcks \subseteq members
    /\ newAcks \subseteq pendingMembers

HiddenPersistence ==
    \A n \in Node :
      /\ acceptedValue[n] = NoValue \/ acceptedEpoch[n] > 0
      /\ acceptedEpoch[n] <= MaxEpoch

HiddenSafety ==
    /\ TypeOK
    /\ HiddenAgreement
    /\ HiddenPhaseDiscipline
    /\ HiddenPersistence

PreparingExists == phase = "preparing"
WritingExists == phase = "writing"
DecisionExists == decided # NoValue
SecondEpochCarry ==
    /\ phase = "writing"
    /\ pendingEpoch = 2
    /\ decided # NoValue
    /\ proposal = decided

NoPreparing == ~PreparingExists
NoWriting == ~WritingExists
NoDecision == ~DecisionExists
NoSecondEpochCarry == ~SecondEpochCarry

Relevant ==
    IF phase = "preparing" THEN members ELSE pendingMembers

HiddenLiveness ==
    \A Q \in SUBSET Node :
      [](/\ phase # "idle"
         /\ <>[](/\ HiddenQuorum(Q, Relevant)
                  /\ Q \subseteq up)
         => <>(phase = "idle"))

UnfairSpec == Init /\ [][Next]_Obs

FairWithoutPrepare ==
    /\ \A n \in Node : WF_Obs(WriteAck(n))
    /\ WF_Obs(InstallView)
    /\ WF_Obs(Commit)

NoPrepareFairSpec == Init /\ [][Next]_Obs /\ FairWithoutPrepare

FairWithoutWrite ==
    /\ \A n \in Node : WF_Obs(PrepareAck(n))
    /\ WF_Obs(InstallView)
    /\ WF_Obs(Commit)

NoWriteFairSpec == Init /\ [][Next]_Obs /\ FairWithoutWrite

FairWithoutCommit ==
    /\ \A n \in Node : WF_Obs(PrepareAck(n))
    /\ \A n \in Node : WF_Obs(WriteAck(n))
    /\ WF_Obs(InstallView)

NoCommitFairSpec == Init /\ [][Next]_Obs /\ FairWithoutCommit

=============================================================================
