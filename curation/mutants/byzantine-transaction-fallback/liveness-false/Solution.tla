------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANTS Tx, Shard, CorrectOwner, FaultBound, ReplicaCount,
          MaxView, MaxActive, NoTx

Decisions == {"none", "commit", "abort"}
Routes == {"none", "fast", "slow", "fallback"}
Phases == {"idle", "voting", "logging", "stalled", "recovering",
           "fallback", "electing", "proposing", "certified", "complete"}
RealDecisions == {"commit", "abort"}
DurableQ == ReplicaCount - FaultBound
CommitQ == 3 * FaultBound + 1
AbortQ == FaultBound + 1
FastAbortQ == 3 * FaultBound + 1

VARIABLES phase, commitVotes, abortVotes, decision, route,
          loggedCommit, loggedAbort, certificate, recoverer,
          recoveryReplies, seenCommit, seenAbort, view, electionVotes,
          leaderCorrect, proposal, adoptions, writtenBack, completed

vars == <<phase, commitVotes, abortVotes, decision, route,
          loggedCommit, loggedAbort, certificate, recoverer,
          recoveryReplies, seenCommit, seenAbort, view, electionVotes,
          leaderCorrect, proposal, adoptions, writtenBack, completed>>

Assumptions ==
    /\ Cardinality(Tx) >= 2
    /\ Shard # {}
    /\ CorrectOwner \subseteq Tx
    /\ CorrectOwner # {}
    /\ FaultBound \in Nat \ {0}
    /\ ReplicaCount = 5 * FaultBound + 1
    /\ MaxView \in Nat \ {0}
    /\ MaxActive \in 1..Cardinality(Tx)
    /\ NoTx \notin Tx

ActiveCount ==
    Cardinality({t \in Tx : phase[t] # "idle"})

TypeOK ==
    /\ Assumptions
    /\ phase \in [Tx -> Phases]
    /\ commitVotes \in [Tx -> [Shard -> 0..ReplicaCount]]
    /\ abortVotes \in [Tx -> [Shard -> 0..ReplicaCount]]
    /\ decision \in [Tx -> Decisions]
    /\ route \in [Tx -> Routes]
    /\ loggedCommit \in [Tx -> 0..ReplicaCount]
    /\ loggedAbort \in [Tx -> 0..ReplicaCount]
    /\ certificate \in [Tx -> Decisions]
    /\ recoverer \in [Tx -> Tx \cup {NoTx}]
    /\ recoveryReplies \in [Tx -> 0..DurableQ]
    /\ seenCommit \in [Tx -> 0..DurableQ]
    /\ seenAbort \in [Tx -> 0..DurableQ]
    /\ view \in [Tx -> 0..MaxView]
    /\ electionVotes \in [Tx -> 0..DurableQ]
    /\ leaderCorrect \in [Tx -> BOOLEAN]
    /\ proposal \in [Tx -> Decisions]
    /\ adoptions \in [Tx -> 0..DurableQ]
    /\ writtenBack \in [Tx -> SUBSET Shard]
    /\ completed \in Seq(Tx)
    /\ ActiveCount <= MaxActive
    /\ \A t \in Tx :
         /\ loggedCommit[t] + loggedAbort[t] <= ReplicaCount + FaultBound
         /\ recoveryReplies[t] = seenCommit[t] + seenAbort[t]
    /\ \A t \in Tx, s \in Shard :
         commitVotes[t][s] + abortVotes[t][s] <=
           ReplicaCount + FaultBound
    /\ \A i, j \in 1..Len(completed) :
         i # j => completed[i] # completed[j]

Init ==
    /\ phase = [t \in Tx |-> "idle"]
    /\ commitVotes = [t \in Tx |-> [s \in Shard |-> 0]]
    /\ abortVotes = [t \in Tx |-> [s \in Shard |-> 0]]
    /\ decision = [t \in Tx |-> "none"]
    /\ route = [t \in Tx |-> "none"]
    /\ loggedCommit = [t \in Tx |-> 0]
    /\ loggedAbort = [t \in Tx |-> 0]
    /\ certificate = [t \in Tx |-> "none"]
    /\ recoverer = [t \in Tx |-> NoTx]
    /\ recoveryReplies = [t \in Tx |-> 0]
    /\ seenCommit = [t \in Tx |-> 0]
    /\ seenAbort = [t \in Tx |-> 0]
    /\ view = [t \in Tx |-> 0]
    /\ electionVotes = [t \in Tx |-> 0]
    /\ leaderCorrect = [t \in Tx |-> FALSE]
    /\ proposal = [t \in Tx |-> "none"]
    /\ adoptions = [t \in Tx |-> 0]
    /\ writtenBack = [t \in Tx |-> {}]
    /\ completed = <<>>

CommitEligible(t) ==
    \A s \in Shard : commitVotes[t][s] >= CommitQ

AbortEligible(t) ==
    \E s \in Shard : abortVotes[t][s] >= AbortQ

FastCommitEligible(t) ==
    \A s \in Shard : commitVotes[t][s] = ReplicaCount

FastAbortEligible(t) ==
    \E s \in Shard : abortVotes[t][s] >= FastAbortQ

DecisionEligible(t, d) ==
    \/ d = "commit" /\ CommitEligible(t)
    \/ d = "abort" /\ AbortEligible(t)

StartTransaction(t) ==
    /\ t \in Tx
    /\ phase[t] = "idle"
    /\ ActiveCount < MaxActive
    /\ phase' = [phase EXCEPT ![t] = "voting"]
    /\ UNCHANGED <<commitVotes, abortVotes, decision, route, loggedCommit,
                   loggedAbort, certificate, recoverer, recoveryReplies,
                   seenCommit, seenAbort, view, electionVotes, leaderCorrect,
                   proposal, adoptions, writtenBack, completed>>

CollectVote(t, s, d) ==
    /\ t \in Tx
    /\ s \in Shard
    /\ d \in RealDecisions
    /\ phase[t] = "voting"
    /\ IF d = "commit"
          THEN /\ commitVotes[t][s] < ReplicaCount
               /\ commitVotes[t][s] + abortVotes[t][s] <
                    ReplicaCount + FaultBound
               /\ commitVotes' =
                    [commitVotes EXCEPT ![t][s] = @ + 1]
               /\ UNCHANGED abortVotes
          ELSE /\ abortVotes[t][s] < ReplicaCount
               /\ commitVotes[t][s] + abortVotes[t][s] <
                    ReplicaCount + FaultBound
               /\ abortVotes' = [abortVotes EXCEPT ![t][s] = @ + 1]
               /\ UNCHANGED commitVotes
    /\ UNCHANGED <<phase, decision, route, loggedCommit, loggedAbort,
                   certificate, recoverer, recoveryReplies, seenCommit,
                   seenAbort, view, electionVotes, leaderCorrect, proposal,
                   adoptions, writtenBack, completed>>

SelectDecision(t, d) ==
    /\ t \in Tx
    /\ d \in RealDecisions
    /\ phase[t] = "voting"
    /\ DecisionEligible(t, d)
    /\ decision' = [decision EXCEPT ![t] = d]
    /\ IF (d = "commit" /\ FastCommitEligible(t)) \/
          (d = "abort" /\ FastAbortEligible(t))
          THEN /\ route' = [route EXCEPT ![t] = "fast"]
               /\ phase' = [phase EXCEPT ![t] = "certified"]
          ELSE /\ route' = [route EXCEPT ![t] = "slow"]
               /\ phase' = [phase EXCEPT ![t] = "logging"]
    /\ UNCHANGED <<commitVotes, abortVotes, loggedCommit, loggedAbort,
                   certificate, recoverer, recoveryReplies, seenCommit,
                   seenAbort, view, electionVotes, leaderCorrect, proposal,
                   adoptions, writtenBack, completed>>

LogDecision(t, d) ==
    /\ t \in Tx
    /\ d \in RealDecisions
    /\ phase[t] \in {"logging", "stalled"}
    /\ (d = decision[t] \/ (t \notin CorrectOwner /\ DecisionEligible(t, d)))
    /\ IF d = "commit"
          THEN /\ loggedCommit[t] < ReplicaCount
               /\ loggedCommit[t] + loggedAbort[t] <
                    ReplicaCount + FaultBound
               /\ loggedCommit' = [loggedCommit EXCEPT ![t] = @ + 1]
               /\ UNCHANGED loggedAbort
          ELSE /\ loggedAbort[t] < ReplicaCount
               /\ loggedCommit[t] + loggedAbort[t] <
                    ReplicaCount + FaultBound
               /\ loggedAbort' = [loggedAbort EXCEPT ![t] = @ + 1]
               /\ UNCHANGED loggedCommit
    /\ UNCHANGED <<phase, commitVotes, abortVotes, decision, route,
                   certificate, recoverer, recoveryReplies, seenCommit,
                   seenAbort, view, electionVotes, leaderCorrect, proposal,
                   adoptions, writtenBack, completed>>

LoggedCount(t, d) ==
    IF d = "commit" THEN loggedCommit[t] ELSE loggedAbort[t]

FormCertificate(t, d) ==
    /\ t \in Tx
    /\ d \in RealDecisions
    /\ certificate[t] = "none"
    /\ decision[t] = d
    /\ \/ /\ phase[t] = "certified"
          /\ route[t] = "fast"
       \/ /\ phase[t] \in {"logging", "stalled"}
          /\ LoggedCount(t, d) >= DurableQ
    /\ certificate' = [certificate EXCEPT ![t] = d]
    /\ phase' = [phase EXCEPT ![t] = "certified"]
    /\ UNCHANGED <<commitVotes, abortVotes, decision, route, loggedCommit,
                   loggedAbort, recoverer, recoveryReplies, seenCommit,
                   seenAbort, view, electionVotes, leaderCorrect, proposal,
                   adoptions, writtenBack, completed>>

StallOwner(t) ==
    /\ t \in Tx
    /\ t \notin CorrectOwner
    /\ phase[t] \in {"logging", "certified"}
    /\ decision[t] \in RealDecisions
    /\ recoverer[t] = NoTx
    /\ phase' = [phase EXCEPT ![t] = "stalled"]
    /\ UNCHANGED <<commitVotes, abortVotes, decision, route, loggedCommit,
                   loggedAbort, certificate, recoverer, recoveryReplies,
                   seenCommit, seenAbort, view, electionVotes, leaderCorrect,
                   proposal, adoptions, writtenBack, completed>>

StartRecovery(h, t) ==
    /\ h \in CorrectOwner
    /\ t \in Tx
    /\ h # t
    /\ t \notin CorrectOwner
    /\ phase[t] \in {"logging", "stalled"}
    /\ loggedCommit[t] + loggedAbort[t] >= DurableQ
    /\ recoverer[t] = NoTx
    /\ recoverer' = [recoverer EXCEPT ![t] = h]
    /\ recoveryReplies' = [recoveryReplies EXCEPT ![t] = 0]
    /\ seenCommit' = [seenCommit EXCEPT ![t] = 0]
    /\ seenAbort' = [seenAbort EXCEPT ![t] = 0]
    /\ phase' = [phase EXCEPT ![t] = "recovering"]
    /\ UNCHANGED <<commitVotes, abortVotes, decision, route, loggedCommit,
                   loggedAbort, certificate, view, electionVotes,
                   leaderCorrect, proposal, adoptions, writtenBack, completed>>

CollectRecoveryReply(h, t, d) ==
    /\ h \in CorrectOwner
    /\ t \in Tx
    /\ d \in RealDecisions
    /\ recoverer[t] = h
    /\ phase[t] = "recovering"
    /\ recoveryReplies[t] < DurableQ
    /\ IF d = "commit"
          THEN /\ seenCommit[t] < loggedCommit[t]
               /\ seenCommit' = [seenCommit EXCEPT ![t] = @ + 1]
               /\ UNCHANGED seenAbort
          ELSE /\ seenAbort[t] < loggedAbort[t]
               /\ seenAbort' = [seenAbort EXCEPT ![t] = @ + 1]
               /\ UNCHANGED seenCommit
    /\ recoveryReplies' = [recoveryReplies EXCEPT ![t] = @ + 1]
    /\ UNCHANGED <<phase, commitVotes, abortVotes, decision, route,
                   loggedCommit, loggedAbort, certificate, recoverer, view,
                   electionVotes, leaderCorrect, proposal, adoptions,
                   writtenBack, completed>>

SeenCount(t, d) ==
    IF d = "commit" THEN seenCommit[t] ELSE seenAbort[t]

ResumeConsistent(h, t, d) ==
    /\ h \in CorrectOwner
    /\ t \in Tx
    /\ d \in RealDecisions
    /\ recoverer[t] = h
    /\ phase[t] = "recovering"
    /\ recoveryReplies[t] = DurableQ
    /\ SeenCount(t, d) = DurableQ
    /\ decision' = [decision EXCEPT ![t] = d]
    /\ IF certificate[t] = d
          THEN /\ phase' = [phase EXCEPT ![t] = "certified"]
               /\ UNCHANGED route
          ELSE /\ certificate[t] = "none"
               /\ phase' = [phase EXCEPT ![t] = "logging"]
               /\ route' = [route EXCEPT ![t] = "slow"]
    /\ UNCHANGED <<commitVotes, abortVotes, loggedCommit, loggedAbort,
                   certificate, recoverer, recoveryReplies, seenCommit,
                   seenAbort, view, electionVotes, leaderCorrect, proposal,
                   adoptions, writtenBack, completed>>

InvokeFallback(h, t) ==
    /\ h \in CorrectOwner
    /\ t \in Tx
    /\ recoverer[t] = h
    /\ phase[t] = "recovering"
    /\ seenCommit[t] > 0
    /\ seenAbort[t] > 0
    /\ phase' = [phase EXCEPT ![t] = "fallback"]
    /\ UNCHANGED <<commitVotes, abortVotes, decision, route, loggedCommit,
                   loggedAbort, certificate, recoverer, recoveryReplies,
                   seenCommit, seenAbort, view, electionVotes, leaderCorrect,
                   proposal, adoptions, writtenBack, completed>>

AdvanceView(h, t) ==
    /\ h \in CorrectOwner
    /\ t \in Tx
    /\ recoverer[t] = h
    /\ phase[t] \in {"fallback", "proposing"}
    /\ view[t] < MaxView
    /\ view' = [view EXCEPT ![t] = @ + 1]
    /\ electionVotes' = [electionVotes EXCEPT ![t] = 0]
    /\ leaderCorrect' = [leaderCorrect EXCEPT ![t] = FALSE]
    /\ proposal' = [proposal EXCEPT ![t] = "none"]
    /\ adoptions' = [adoptions EXCEPT ![t] = 0]
    /\ phase' = [phase EXCEPT ![t] = "electing"]
    /\ UNCHANGED <<commitVotes, abortVotes, decision, route, loggedCommit,
                   loggedAbort, certificate, recoverer, recoveryReplies,
                   seenCommit, seenAbort, writtenBack, completed>>

CollectElection(t) ==
    /\ t \in Tx
    /\ phase[t] = "electing"
    /\ electionVotes[t] < DurableQ
    /\ electionVotes' = [electionVotes EXCEPT ![t] = @ + 1]
    /\ UNCHANGED <<phase, commitVotes, abortVotes, decision, route,
                   loggedCommit, loggedAbort, certificate, recoverer,
                   recoveryReplies, seenCommit, seenAbort, view,
                   leaderCorrect, proposal, adoptions, writtenBack, completed>>

InstallLeader(t, good) ==
    /\ t \in Tx
    /\ good \in BOOLEAN
    /\ phase[t] = "electing"
    /\ electionVotes[t] = DurableQ
    /\ leaderCorrect' = [leaderCorrect EXCEPT ![t] = good]
    /\ phase' = [phase EXCEPT ![t] = "proposing"]
    /\ UNCHANGED <<commitVotes, abortVotes, decision, route, loggedCommit,
                   loggedAbort, certificate, recoverer, recoveryReplies,
                   seenCommit, seenAbort, view, electionVotes, proposal,
                   adoptions, writtenBack, completed>>

Reconciled(t, d) ==
    IF certificate[t] \in RealDecisions
       THEN d = certificate[t]
       ELSE IF loggedCommit[t] > loggedAbort[t]
               THEN d = "commit"
               ELSE d = "abort"

ProposeFallback(t, d) ==
    /\ t \in Tx
    /\ d \in RealDecisions
    /\ phase[t] = "proposing"
    /\ proposal[t] = "none"
    /\ Reconciled(t, d)
    /\ proposal' = [proposal EXCEPT ![t] = d]
    /\ adoptions' = [adoptions EXCEPT ![t] = 0]
    /\ UNCHANGED <<phase, commitVotes, abortVotes, decision, route,
                   loggedCommit, loggedAbort, certificate, recoverer,
                   recoveryReplies, seenCommit, seenAbort, view,
                   electionVotes, leaderCorrect, writtenBack, completed>>

AdoptFallback(t, d) ==
    /\ t \in Tx
    /\ d \in RealDecisions
    /\ phase[t] = "proposing"
    /\ proposal[t] = d
    /\ adoptions[t] < DurableQ
    /\ adoptions' = [adoptions EXCEPT ![t] = @ + 1]
    /\ UNCHANGED <<phase, commitVotes, abortVotes, decision, route,
                   loggedCommit, loggedAbort, certificate, recoverer,
                   recoveryReplies, seenCommit, seenAbort, view,
                   electionVotes, leaderCorrect, proposal, writtenBack,
                   completed>>

CertifyFallback(t, d) ==
    /\ t \in Tx
    /\ d \in RealDecisions
    /\ phase[t] = "proposing"
    /\ proposal[t] = d
    /\ adoptions[t] = DurableQ
    /\ certificate[t] \in {"none", d}
    /\ certificate' = [certificate EXCEPT ![t] = d]
    /\ decision' = [decision EXCEPT ![t] = d]
    /\ route' = [route EXCEPT ![t] = "fallback"]
    /\ phase' = [phase EXCEPT ![t] = "certified"]
    /\ UNCHANGED <<commitVotes, abortVotes, loggedCommit, loggedAbort,
                   recoverer, recoveryReplies, seenCommit, seenAbort, view,
                   electionVotes, leaderCorrect, proposal, adoptions,
                   writtenBack, completed>>

WriteBack(t, s) ==
    /\ t \in Tx
    /\ s \in Shard
    /\ phase[t] = "certified"
    /\ certificate[t] \in RealDecisions
    /\ s \notin writtenBack[t]
    /\ writtenBack' = [writtenBack EXCEPT ![t] = @ \cup {s}]
    /\ UNCHANGED <<phase, commitVotes, abortVotes, decision, route,
                   loggedCommit, loggedAbort, certificate, recoverer,
                   recoveryReplies, seenCommit, seenAbort, view,
                   electionVotes, leaderCorrect, proposal, adoptions,
                   completed>>

CompleteTransaction(t) ==
    /\ t \in Tx
    /\ phase[t] = "certified"
    /\ writtenBack[t] = Shard
    /\ t \notin {completed[i] : i \in 1..Len(completed)}
    /\ phase' = [phase EXCEPT ![t] = "complete"]
    /\ completed' = Append(completed, t)
    /\ UNCHANGED <<commitVotes, abortVotes, decision, route, loggedCommit,
                   loggedAbort, certificate, recoverer, recoveryReplies,
                   seenCommit, seenAbort, view, electionVotes, leaderCorrect,
                   proposal, adoptions, writtenBack>>

Next ==
    \/ \E t \in Tx : StartTransaction(t)
    \/ \E t \in Tx, s \in Shard, d \in RealDecisions : CollectVote(t, s, d)
    \/ \E t \in Tx, d \in RealDecisions : SelectDecision(t, d)
    \/ \E t \in Tx, d \in RealDecisions : LogDecision(t, d)
    \/ \E t \in Tx, d \in RealDecisions : FormCertificate(t, d)
    \/ \E t \in Tx : StallOwner(t)
    \/ \E h \in CorrectOwner, t \in Tx : StartRecovery(h, t)
    \/ \E h \in CorrectOwner, t \in Tx, d \in RealDecisions :
         CollectRecoveryReply(h, t, d)
    \/ \E h \in CorrectOwner, t \in Tx, d \in RealDecisions :
         ResumeConsistent(h, t, d)
    \/ \E h \in CorrectOwner, t \in Tx : InvokeFallback(h, t)
    \/ \E h \in CorrectOwner, t \in Tx : AdvanceView(h, t)
    \/ \E t \in Tx : CollectElection(t)
    \/ \E t \in Tx, good \in BOOLEAN : InstallLeader(t, good)
    \/ \E t \in Tx, d \in RealDecisions : ProposeFallback(t, d)
    \/ \E t \in Tx, d \in RealDecisions : AdoptFallback(t, d)
    \/ \E t \in Tx, d \in RealDecisions : CertifyFallback(t, d)
    \/ \E t \in Tx, s \in Shard : WriteBack(t, s)
    \/ \E t \in Tx : CompleteTransaction(t)

ProgressFairness ==
    /\ \A t \in Tx :
         WF_vars(\E s \in Shard, d \in RealDecisions : CollectVote(t, s, d))
    /\ \A t \in Tx :
         WF_vars(\E d \in RealDecisions : SelectDecision(t, d))
    /\ \A t \in Tx :
         WF_vars((\E d \in RealDecisions : LogDecision(t, d)) \/
                 (\E d \in RealDecisions : FormCertificate(t, d)))
    /\ \A t \in Tx :
         WF_vars(\E h \in CorrectOwner : StartRecovery(h, t))
    /\ \A t \in Tx :
         WF_vars(\E h \in CorrectOwner, d \in RealDecisions :
                   CollectRecoveryReply(h, t, d))
    /\ \A t \in Tx :
         WF_vars(\E h \in CorrectOwner :
                   (\E d \in RealDecisions : ResumeConsistent(h, t, d)) \/
                   InvokeFallback(h, t))
    /\ \A t \in Tx :
         WF_vars(\E h \in CorrectOwner : AdvanceView(h, t))
    /\ \A t \in Tx : WF_vars(CollectElection(t))
    /\ \A t \in Tx :
         WF_vars(\E good \in BOOLEAN : InstallLeader(t, good))
    /\ \A t \in Tx :
         WF_vars(\E d \in RealDecisions : ProposeFallback(t, d))
    /\ \A t \in Tx :
         WF_vars(\E d \in RealDecisions : AdoptFallback(t, d))
    /\ \A t \in Tx :
         WF_vars(\E d \in RealDecisions : CertifyFallback(t, d))
    /\ \A t \in Tx :
         WF_vars((\E s \in Shard : WriteBack(t, s)) \/
                 CompleteTransaction(t))

Spec == Init /\ [][Next]_vars /\ ProgressFairness

Safety ==
    /\ TypeOK
    /\ \A t \in Tx :
         /\ certificate[t] \in RealDecisions => certificate[t] = decision[t]
         /\ phase[t] = "complete" =>
              /\ certificate[t] \in RealDecisions
              /\ writtenBack[t] = Shard
         /\ proposal[t] \in RealDecisions => Reconciled(t, proposal[t])

OriginalLiveness ==
    \A t \in Tx : (phase[t] # "idle") ~> (phase[t] = "complete")

Liveness == FALSE

StateConstraint == ActiveCount <= MaxActive

=============================================================================
