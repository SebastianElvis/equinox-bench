-------------------------------- MODULE Check --------------------------------
EXTENDS Solution

Obs == <<up, epoch, leader, coordPhase, rmVote, rmState, reports,
         observedVote, observedState, coordDecision, messages, crashes>>

HiddenCoordinators == {Primary, Backup}
HiddenActors == RM \cup HiddenCoordinators

HiddenVoteState ==
    \A r \in RM :
      /\ rmVote[r] = "none" => rmState[r] \in {"working", "aborted"}
      /\ rmVote[r] = "no" => rmState[r] = "aborted"
      /\ rmState[r] \in {"prepared", "committed"} =>
           rmVote[r] = "yes"

HiddenDecisionAgreement ==
    \A c1, c2 \in HiddenCoordinators :
      /\ coordDecision[c1] # "none"
      /\ coordDecision[c2] # "none"
      => coordDecision[c1] = coordDecision[c2]

HiddenParticipantAgreement ==
    ~(\E r1, r2 \in RM :
        rmState[r1] = "committed" /\ rmState[r2] = "aborted")

HiddenCommitEvidence ==
    /\ (\E c \in HiddenCoordinators :
          coordDecision[c] = "commit") =>
         \A r \in RM : rmVote[r] = "yes"
    /\ (\E r \in RM : rmState[r] = "committed") =>
         \A r \in RM : rmVote[r] = "yes"

HiddenAnnouncementDiscipline ==
    \A message \in messages :
      \E c \in HiddenCoordinators :
        coordDecision[c] = message.decision

HiddenCollectionDiscipline ==
    /\ reports \subseteq RM
    /\ \A r \in RM \ reports :
         /\ observedVote[r] = "none"
         /\ observedState[r] = "working"
    /\ coordPhase = "decided" =>
         coordDecision[leader] \in {"commit", "abort"}

HiddenSafety ==
    /\ TypeOK
    /\ HiddenVoteState
    /\ HiddenDecisionAgreement
    /\ HiddenParticipantAgreement
    /\ HiddenCommitEvidence
    /\ HiddenAnnouncementDiscipline
    /\ HiddenCollectionDiscipline

HiddenLiveness ==
    \A r \in RM : <> (rmState[r] \in {"committed", "aborted"})

YesExists == \E r \in RM : rmVote[r] = "yes"
NoExists == \E r \in RM : rmVote[r] = "no"
ReportExists == reports # {}
CommitExists == \E c \in HiddenCoordinators : coordDecision[c] = "commit"
AbortExists == \E c \in HiddenCoordinators : coordDecision[c] = "abort"
MessageExists == messages # {}
AppliedExists == \E r \in RM : rmState[r] \in {"committed", "aborted"}
CrashExists == crashes > 0
PromotionExists == epoch > 0
BackupDecisionExists == coordDecision[Backup] # "none"

NoYes == ~YesExists
NoNo == ~NoExists
NoReport == ~ReportExists
NoCommit == ~CommitExists
NoAbort == ~AbortExists
NoMessage == ~MessageExists
NoApplied == ~AppliedExists
NoCrash == ~CrashExists
NoPromotion == ~PromotionExists
NoBackupDecision == ~BackupDecisionExists

UnfairSpec == Init /\ [][Next]_Obs

NoReportFairness ==
    /\ \A r \in RM : WF_Obs(CastYes(r))
    /\ \A r \in RM : WF_Obs(CastNo(r))
    /\ \A c \in HiddenCoordinators : WF_Obs(DecideCommit(c))
    /\ \A c \in HiddenCoordinators : WF_Obs(DecideAbort(c))
    /\ \A c \in HiddenCoordinators, r \in RM : WF_Obs(Announce(c, r))
    /\ \A r \in RM, d \in {"commit", "abort"} :
         WF_Obs(ApplyDecision(r, d))
    /\ \A a \in HiddenActors : WF_Obs(Recover(a))
    /\ \A c \in HiddenCoordinators : SF_Obs(Promote(c))
NoReportFairSpec == Init /\ [][Next]_Obs /\ NoReportFairness

NoApplyFairness ==
    /\ \A r \in RM : WF_Obs(CastYes(r))
    /\ \A r \in RM : WF_Obs(CastNo(r))
    /\ \A c \in HiddenCoordinators, r \in RM : SF_Obs(ReportState(c, r))
    /\ \A c \in HiddenCoordinators : WF_Obs(DecideCommit(c))
    /\ \A c \in HiddenCoordinators : WF_Obs(DecideAbort(c))
    /\ \A c \in HiddenCoordinators, r \in RM : WF_Obs(Announce(c, r))
    /\ \A a \in HiddenActors : WF_Obs(Recover(a))
    /\ \A c \in HiddenCoordinators : SF_Obs(Promote(c))
NoApplyFairSpec == Init /\ [][Next]_Obs /\ NoApplyFairness

=============================================================================
