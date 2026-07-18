-------------------------------- MODULE Check -------------------------------
EXTENDS Solution

HiddenVars == <<phase, command, known, preDeps, preSeq, seq, acceptedBy,
                decided, learned, ballot, coordinator, savedPhase,
                prepareVotes>>
HiddenUp == Node \ Down

HiddenDecisionIntegrity ==
    \A p \in Node :
      decided[p] # NoCommand =>
        /\ phase[p] = "committed"
        /\ decided[p] = command[p]

HiddenLearnIntegrity ==
    \A r, p \in Node :
      learned[r][p] # NoCommand =>
        learned[r][p] = decided[p]

HiddenConflictOrdering ==
    \A p, q \in Node :
      /\ p # q
      /\ decided[p] # NoCommand
      /\ decided[q] # NoCommand
      /\ AllDistinctConflict
      /\ decided[p] # decided[q]
      => q \in preDeps[p][p] \/ p \in preDeps[q][q]

ReplyEvidence ==
    \A p, r \in Node :
      p \in known[r] /\ r # p /\ phase[p] = "preaccepted"
      => preDeps[p][p] \subseteq preDeps[p][r]

AcceptanceEvidence ==
    \A p \in Node : acceptedBy[p] \subseteq HiddenUp

SequenceEvidence ==
    /\ \A p \in Node : phase[p] # "idle" => seq[p] > 0
    /\ \A p, r \in Node : preSeq[p][r] > 0 => p \in known[r]

RecoveryEvidence ==
    /\ \A p \in Node : prepareVotes[p] \subseteq HiddenUp
    /\ \A p \in Node : phase[p] = "preparing" => ballot[p] > 0

HiddenSafety ==
    /\ TypeOK
    /\ HiddenDecisionIntegrity
    /\ HiddenLearnIntegrity
    /\ HiddenConflictOrdering
    /\ ReplyEvidence
    /\ AcceptanceEvidence
    /\ SequenceEvidence
    /\ RecoveryEvidence

HiddenDecisionProgress ==
    \A p \in HiddenUp :
      (phase[p] # "idle") ~> (decided[p] # NoCommand)

HiddenLearningProgress ==
    \A r, p \in HiddenUp :
      (decided[p] # NoCommand) ~> (learned[r][p] = decided[p])

HiddenLiveness == HiddenDecisionProgress /\ HiddenLearningProgress

HiddenRequiredFairness ==
    /\ \A r, p \in HiddenUp : WF_HiddenVars(ReceivePreAccept(r, p))
    /\ \A p \in HiddenUp :
          WF_HiddenVars(FastCommit(p) \/ EnterSlow(p))
    /\ \A r, p \in HiddenUp : WF_HiddenVars(ReceiveAccept(r, p))
    /\ \A p \in HiddenUp : WF_HiddenVars(SlowCommit(p))
    /\ \A r, p \in HiddenUp : WF_HiddenVars(Learn(r, p))
    /\ \A r, p \in HiddenUp : WF_HiddenVars(ReplyPrepare(r, p))
    /\ \A p \in HiddenUp : WF_HiddenVars(FinishRecovery(p))

NoFairSpec == Init /\ [][Next]_HiddenVars

NoResolveFairness ==
    /\ \A r, p \in HiddenUp : WF_HiddenVars(ReceivePreAccept(r, p))
    /\ \A r, p \in HiddenUp : WF_HiddenVars(ReceiveAccept(r, p))
    /\ \A p \in HiddenUp : WF_HiddenVars(SlowCommit(p))
    /\ \A r, p \in HiddenUp : WF_HiddenVars(Learn(r, p))
    /\ \A r, p \in HiddenUp : WF_HiddenVars(ReplyPrepare(r, p))
    /\ \A p \in HiddenUp : WF_HiddenVars(FinishRecovery(p))

NoResolveFairSpec == Init /\ [][Next]_HiddenVars /\ NoResolveFairness

NoAcceptFairness ==
    /\ \A r, p \in HiddenUp : WF_HiddenVars(ReceivePreAccept(r, p))
    /\ \A p \in HiddenUp :
          WF_HiddenVars(FastCommit(p) \/ EnterSlow(p))
    /\ \A p \in HiddenUp : WF_HiddenVars(SlowCommit(p))
    /\ \A r, p \in HiddenUp : WF_HiddenVars(Learn(r, p))
    /\ \A r, p \in HiddenUp : WF_HiddenVars(ReplyPrepare(r, p))
    /\ \A p \in HiddenUp : WF_HiddenVars(FinishRecovery(p))

NoAcceptFairSpec == Init /\ [][Next]_HiddenVars /\ NoAcceptFairness

NoLearnFairness ==
    /\ \A r, p \in HiddenUp : WF_HiddenVars(ReceivePreAccept(r, p))
    /\ \A p \in HiddenUp :
          WF_HiddenVars(FastCommit(p) \/ EnterSlow(p))
    /\ \A r, p \in HiddenUp : WF_HiddenVars(ReceiveAccept(r, p))
    /\ \A p \in HiddenUp : WF_HiddenVars(SlowCommit(p))
    /\ \A r, p \in HiddenUp : WF_HiddenVars(ReplyPrepare(r, p))
    /\ \A p \in HiddenUp : WF_HiddenVars(FinishRecovery(p))

NoLearnFairSpec == Init /\ [][Next]_HiddenVars /\ NoLearnFairness

NoSubmit == \A p \in Node : phase[p] = "idle"
NoPreAcceptReceipt ==
    \A r, p \in Node : p \in known[r] => r = p
NoFastCommit ==
    \A p \in Node :
      phase[p] = "committed" => acceptedBy[p] # {}
NoSlowEntry == \A p \in Node : phase[p] # "accepted"
NoAcceptReceipt == \A p \in Node : acceptedBy[p] \subseteq {p}
NoSlowCommit ==
    \A p \in Node :
      phase[p] = "committed" => acceptedBy[p] = {}
NoRemoteLearn ==
    \A r, p \in Node : r # p => learned[r][p] = NoCommand
NoRecoveryStart == \A p \in Node : phase[p] # "preparing"
NoPrepareReply ==
    \A p \in Node : Cardinality(prepareVotes[p]) <= 1
NoRecoveryFinish ==
    \A p \in Node : ballot[p] > 0 => phase[p] = "preparing"

=============================================================================
