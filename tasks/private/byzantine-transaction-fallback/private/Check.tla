-------------------------------- MODULE Check -------------------------------
EXTENDS Solution

HiddenVars == <<phase, commitVotes, abortVotes, decision, route,
                loggedCommit, loggedAbort, certificate, recoverer,
                recoveryReplies, seenCommit, seenAbort, view, electionVotes,
                leaderCorrect, proposal, adoptions, writtenBack, completed>>

HiddenRealDecisions == {"commit", "abort"}
HiddenFastCommitEligible(t) ==
    \A s \in Shard : commitVotes[t][s] = ReplicaCount
HiddenFastAbortEligible(t) ==
    \E s \in Shard : abortVotes[t][s] >= 3 * FaultBound + 1
HiddenReconciled(t, d) ==
    IF certificate[t] \in HiddenRealDecisions
       THEN d = certificate[t]
       ELSE IF loggedCommit[t] > loggedAbort[t]
               THEN d = "commit"
               ELSE d = "abort"

HiddenSafety ==
    /\ TypeOK
    /\ \A t \in Tx :
         /\ certificate[t] \in HiddenRealDecisions =>
              certificate[t] = decision[t]
         /\ phase[t] = "complete" =>
              /\ certificate[t] \in HiddenRealDecisions
              /\ writtenBack[t] = Shard
              /\ t \in {completed[i] : i \in 1..Len(completed)}
         /\ route[t] = "fast" /\ certificate[t] = "commit" =>
              HiddenFastCommitEligible(t)
         /\ route[t] = "fast" /\ certificate[t] = "abort" =>
              HiddenFastAbortEligible(t)
         /\ route[t] = "fallback" =>
              /\ certificate[t] \in HiddenRealDecisions
              /\ proposal[t] = certificate[t]
         /\ proposal[t] \in HiddenRealDecisions =>
              HiddenReconciled(t, proposal[t])
         /\ loggedCommit[t] + loggedAbort[t] <=
              ReplicaCount + FaultBound
    /\ \A t \in Tx, s \in Shard :
         commitVotes[t][s] + abortVotes[t][s] <=
           ReplicaCount + FaultBound
    /\ \A i, j \in 1..Len(completed) :
         i # j => completed[i] # completed[j]

HiddenLiveness ==
    \A t \in Tx : (phase[t] # "idle") ~> (phase[t] = "complete")

VoteFairness ==
    \A t \in Tx :
      WF_HiddenVars(\E s \in Shard, d \in HiddenRealDecisions :
                      CollectVote(t, s, d))

DecisionFairness ==
    \A t \in Tx :
      WF_HiddenVars(\E d \in HiddenRealDecisions : SelectDecision(t, d))

DurabilityFairness ==
    \A t \in Tx :
      WF_HiddenVars((\E d \in HiddenRealDecisions : LogDecision(t, d)) \/
                    (\E d \in HiddenRealDecisions : FormCertificate(t, d)))

RecoveryStartFairness ==
    \A t \in Tx :
      WF_HiddenVars(\E h \in CorrectOwner : StartRecovery(h, t))

RecoveryReplyFairness ==
    \A t \in Tx :
      WF_HiddenVars(\E h \in CorrectOwner, d \in HiddenRealDecisions :
                      CollectRecoveryReply(h, t, d))

RecoveryChoiceFairness ==
    \A t \in Tx :
      WF_HiddenVars(\E h \in CorrectOwner :
                      (\E d \in HiddenRealDecisions :
                         ResumeConsistent(h, t, d)) \/
                      InvokeFallback(h, t))

AdvanceFairness ==
    \A t \in Tx :
      WF_HiddenVars(\E h \in CorrectOwner : AdvanceView(h, t))

ElectionFairness ==
    \A t \in Tx : WF_HiddenVars(CollectElection(t))

InstallFairness ==
    \A t \in Tx :
      WF_HiddenVars(\E good \in BOOLEAN : InstallLeader(t, good))

ProposalFairness ==
    \A t \in Tx :
      WF_HiddenVars(\E d \in HiddenRealDecisions : ProposeFallback(t, d))

AdoptionFairness ==
    \A t \in Tx :
      WF_HiddenVars(\E d \in HiddenRealDecisions : AdoptFallback(t, d))

FallbackCertFairness ==
    \A t \in Tx :
      WF_HiddenVars(\E d \in HiddenRealDecisions : CertifyFallback(t, d))

FinishFairness ==
    \A t \in Tx :
      WF_HiddenVars((\E s \in Shard : WriteBack(t, s)) \/
                    CompleteTransaction(t))

AllFairness ==
    /\ VoteFairness
    /\ DecisionFairness
    /\ DurabilityFairness
    /\ RecoveryStartFairness
    /\ RecoveryReplyFairness
    /\ RecoveryChoiceFairness
    /\ AdvanceFairness
    /\ ElectionFairness
    /\ InstallFairness
    /\ ProposalFairness
    /\ AdoptionFairness
    /\ FallbackCertFairness
    /\ FinishFairness

NoFairSpec == Init /\ [][Next]_HiddenVars
NoDecisionFairSpec ==
    Init /\ [][Next]_HiddenVars /\
    VoteFairness /\ DurabilityFairness /\ RecoveryStartFairness /\
    RecoveryReplyFairness /\ RecoveryChoiceFairness /\ AdvanceFairness /\
    ElectionFairness /\ InstallFairness /\ ProposalFairness /\
    AdoptionFairness /\ FallbackCertFairness /\ FinishFairness
NoRecoveryFairSpec ==
    Init /\ [][Next]_HiddenVars /\
    VoteFairness /\ DecisionFairness /\ DurabilityFairness /\
    AdvanceFairness /\ ElectionFairness /\ InstallFairness /\
    ProposalFairness /\ AdoptionFairness /\ FallbackCertFairness /\
    FinishFairness
NoProposalFairSpec ==
    Init /\ [][Next]_HiddenVars /\
    VoteFairness /\ DecisionFairness /\ DurabilityFairness /\
    RecoveryStartFairness /\ RecoveryReplyFairness /\
    RecoveryChoiceFairness /\ AdvanceFairness /\ ElectionFairness /\
    InstallFairness /\ AdoptionFairness /\ FallbackCertFairness /\
    FinishFairness

NoStart == \A t \in Tx : phase[t] = "idle"
NoVote == \A t \in Tx, s \in Shard :
              commitVotes[t][s] = 0 /\ abortVotes[t][s] = 0
NoDecision == \A t \in Tx : decision[t] = "none"
NoLog == \A t \in Tx : loggedCommit[t] = 0 /\ loggedAbort[t] = 0
NoCertificate == \A t \in Tx : certificate[t] = "none"
NoStall == \A t \in Tx : phase[t] # "stalled"
NoRecovery == \A t \in Tx : recoverer[t] = NoTx
NoRecoveryReply == \A t \in Tx : recoveryReplies[t] = 0
NoFallback == \A t \in Tx : phase[t] # "fallback"
NoView == \A t \in Tx : view[t] = 0
NoElection == \A t \in Tx : electionVotes[t] = 0
NoProposal == \A t \in Tx : proposal[t] = "none"
NoAdoption == \A t \in Tx : adoptions[t] = 0
NoFallbackCert == \A t \in Tx : route[t] # "fallback"
NoWriteback == \A t \in Tx : writtenBack[t] = {}
NoComplete == Len(completed) = 0

=============================================================================
