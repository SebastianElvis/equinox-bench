------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Integers, FiniteSets

CONSTANTS RM, Primary, Backup, MaxEpoch, MaxCrashes

Coordinators == {Primary, Backup}
Actors == RM \cup Coordinators
Votes == {"none", "yes", "no"}
RMStates == {"working", "prepared", "committed", "aborted"}
Decisions == {"none", "commit", "abort"}
Message == [epoch : 0..MaxEpoch, decision : {"commit", "abort"}, target : RM]

VARIABLES up, epoch, leader, coordPhase, rmVote, rmState, reports,
          observedVote, observedState, coordDecision, messages, crashes

vars == <<up, epoch, leader, coordPhase, rmVote, rmState, reports,
          observedVote, observedState, coordDecision, messages, crashes>>

EmptyVotes == [r \in RM |-> "none"]
WorkingStates == [r \in RM |-> "working"]

Init ==
    /\ up = [a \in Actors |-> TRUE]
    /\ epoch = 0
    /\ leader = Primary
    /\ coordPhase = "collecting"
    /\ rmVote = EmptyVotes
    /\ rmState = WorkingStates
    /\ reports = {}
    /\ observedVote = EmptyVotes
    /\ observedState = WorkingStates
    /\ coordDecision = [c \in Coordinators |-> "none"]
    /\ messages = {}
    /\ crashes = 0

CastYes(rm) ==
    /\ rm \in RM
    /\ up[rm]
    /\ rmVote[rm] = "none"
    /\ rmState[rm] = "working"
    /\ rmVote' = [rmVote EXCEPT ![rm] = "yes"]
    /\ rmState' = [rmState EXCEPT ![rm] = "prepared"]
    /\ UNCHANGED <<up, epoch, leader, coordPhase, reports, observedVote,
                   observedState, coordDecision, messages, crashes>>

CastNo(rm) ==
    /\ rm \in RM
    /\ up[rm]
    /\ rmVote[rm] = "none"
    /\ rmState[rm] = "working"
    /\ rmVote' = [rmVote EXCEPT ![rm] = "no"]
    /\ rmState' = [rmState EXCEPT ![rm] = "aborted"]
    /\ UNCHANGED <<up, epoch, leader, coordPhase, reports, observedVote,
                   observedState, coordDecision, messages, crashes>>

ReportState(coordinator, rm) ==
    /\ coordinator \in Coordinators
    /\ rm \in RM
    /\ coordinator = leader
    /\ up[coordinator]
    /\ up[rm]
    /\ coordPhase = "collecting"
    /\ \/ rm \notin reports
       \/ observedVote[rm] # rmVote[rm]
       \/ observedState[rm] # rmState[rm]
    /\ reports' = reports \cup {rm}
    /\ observedVote' = [observedVote EXCEPT ![rm] = rmVote[rm]]
    /\ observedState' = [observedState EXCEPT ![rm] = rmState[rm]]
    /\ UNCHANGED <<up, epoch, leader, coordPhase, rmVote, rmState,
                   coordDecision, messages, crashes>>

CommitEvidence ==
    \/ /\ reports = RM
       /\ \A r \in RM : observedVote[r] = "yes"
    \/ \E r \in reports : observedState[r] = "committed"

AbortEvidence ==
    /\ reports = RM
    /\ ~(\E r \in RM : observedState[r] = "committed")
    /\ \E r \in RM :
         observedVote[r] = "no" \/ observedState[r] = "aborted"

DecideCommit(coordinator) ==
    /\ coordinator \in Coordinators
    /\ coordinator = leader
    /\ up[coordinator]
    /\ coordPhase = "collecting"
    /\ CommitEvidence
    /\ coordDecision[coordinator] = "none"
    /\ coordDecision' =
         [coordDecision EXCEPT ![coordinator] = "commit"]
    /\ coordPhase' = "decided"
    /\ UNCHANGED <<up, epoch, leader, rmVote, rmState, reports,
                   observedVote, observedState, messages, crashes>>

DecideAbort(coordinator) ==
    /\ coordinator \in Coordinators
    /\ coordinator = leader
    /\ up[coordinator]
    /\ coordPhase = "collecting"
    /\ AbortEvidence
    /\ coordDecision[coordinator] = "none"
    /\ coordDecision' =
         [coordDecision EXCEPT ![coordinator] = "abort"]
    /\ coordPhase' = "decided"
    /\ UNCHANGED <<up, epoch, leader, rmVote, rmState, reports,
                   observedVote, observedState, messages, crashes>>

Announce(coordinator, rm) ==
    /\ coordinator \in Coordinators
    /\ rm \in RM
    /\ coordinator = leader
    /\ up[coordinator]
    /\ up[rm]
    /\ coordPhase = "decided"
    /\ coordDecision[coordinator] \in {"commit", "abort"}
    /\ LET message ==
             [epoch |-> epoch,
              decision |-> coordDecision[coordinator],
              target |-> rm]
       IN /\ message \notin messages
          /\ messages' = messages \cup {message}
    /\ UNCHANGED <<up, epoch, leader, coordPhase, rmVote, rmState,
                   reports, observedVote, observedState, coordDecision,
                   crashes>>

ApplyDecision(rm, decision) ==
    /\ rm \in RM
    /\ decision \in {"commit", "abort"}
    /\ up[rm]
    /\ \E message \in messages :
         /\ message.target = rm
         /\ message.decision = decision
    /\ IF decision = "commit"
         THEN /\ rmState[rm] = "prepared"
              /\ rmState' = [rmState EXCEPT ![rm] = "committed"]
         ELSE /\ rmState[rm] \in {"working", "prepared"}
              /\ rmState' = [rmState EXCEPT ![rm] = "aborted"]
    /\ UNCHANGED <<up, epoch, leader, coordPhase, rmVote, reports,
                   observedVote, observedState, coordDecision, messages,
                   crashes>>

Crash(actor) ==
    /\ actor \in Actors
    /\ up[actor]
    /\ crashes < MaxCrashes
    /\ up' = [up EXCEPT ![actor] = FALSE]
    /\ crashes' = crashes + 1
    /\ IF actor = leader /\ coordDecision[leader] = "none"
         THEN /\ coordPhase' = "collecting"
              /\ reports' = {}
              /\ observedVote' = EmptyVotes
              /\ observedState' = WorkingStates
         ELSE /\ UNCHANGED <<coordPhase, reports, observedVote,
                             observedState>>
    /\ rmVote' = IF actor \in RM
                    THEN [rmVote EXCEPT ![actor] = "none"]
                    ELSE rmVote
    /\ UNCHANGED <<epoch, leader, rmState, coordDecision, messages>>

Recover(actor) ==
    /\ actor \in Actors
    /\ ~up[actor]
    /\ up' = [up EXCEPT ![actor] = TRUE]
    /\ UNCHANGED <<epoch, leader, coordPhase, rmVote, rmState, reports,
                   observedVote, observedState, coordDecision, messages,
                   crashes>>

Promote(coordinator) ==
    /\ coordinator \in Coordinators
    /\ coordinator # leader
    /\ up[coordinator]
    /\ ~up[leader]
    /\ epoch < MaxEpoch
    /\ epoch' = epoch + 1
    /\ leader' = coordinator
    /\ coordPhase' =
         IF coordDecision[coordinator] = "none"
           THEN "collecting"
           ELSE "decided"
    /\ reports' = {}
    /\ observedVote' = EmptyVotes
    /\ observedState' = WorkingStates
    /\ UNCHANGED <<up, rmVote, rmState, coordDecision, messages, crashes>>

Next ==
    \/ \E r \in RM : CastYes(r)
    \/ \E r \in RM : CastNo(r)
    \/ \E c \in Coordinators, r \in RM : ReportState(c, r)
    \/ \E c \in Coordinators : DecideCommit(c)
    \/ \E c \in Coordinators : DecideAbort(c)
    \/ \E c \in Coordinators, r \in RM : Announce(c, r)
    \/ \E r \in RM, d \in {"commit", "abort"} : ApplyDecision(r, d)
    \/ \E a \in Actors : Crash(a)
    \/ \E a \in Actors : Recover(a)
    \/ \E c \in Coordinators : Promote(c)

Fairness ==
    /\ \A r \in RM : WF_vars(CastYes(r))
    /\ \A r \in RM : WF_vars(CastNo(r))
    /\ \A c \in Coordinators, r \in RM : SF_vars(ReportState(c, r))
    /\ \A c \in Coordinators : WF_vars(DecideCommit(c))
    /\ \A c \in Coordinators : WF_vars(DecideAbort(c))
    /\ \A c \in Coordinators, r \in RM : WF_vars(Announce(c, r))
    /\ \A r \in RM, d \in {"commit", "abort"} :
         WF_vars(ApplyDecision(r, d))
    /\ \A a \in Actors : WF_vars(Recover(a))
    /\ \A c \in Coordinators : SF_vars(Promote(c))

Spec == Init /\ [][Next]_vars /\ Fairness

TypeOK ==
    /\ RM # {}
    /\ Primary # Backup
    /\ Coordinators \cap RM = {}
    /\ MaxEpoch \in Nat \ {0}
    /\ MaxCrashes \in Nat \ {0}
    /\ up \in [Actors -> BOOLEAN]
    /\ epoch \in 0..MaxEpoch
    /\ leader \in Coordinators
    /\ coordPhase \in {"collecting", "decided"}
    /\ rmVote \in [RM -> Votes]
    /\ rmState \in [RM -> RMStates]
    /\ reports \subseteq RM
    /\ observedVote \in [RM -> Votes]
    /\ observedState \in [RM -> RMStates]
    /\ coordDecision \in [Coordinators -> Decisions]
    /\ messages \subseteq Message
    /\ crashes \in 0..MaxCrashes

VoteStateSafety ==
    \A r \in RM :
      /\ rmVote[r] = "none" =>
           rmState[r] \in {"working", "aborted"}
      /\ rmVote[r] = "no" => rmState[r] = "aborted"
      /\ rmState[r] \in {"prepared", "committed"} =>
           rmVote[r] = "yes"

DecisionAgreement ==
    \A c1, c2 \in Coordinators :
      /\ coordDecision[c1] # "none"
      /\ coordDecision[c2] # "none"
      => coordDecision[c1] = coordDecision[c2]

ParticipantAgreement ==
    ~(\E r1, r2 \in RM :
        rmState[r1] = "committed" /\ rmState[r2] = "aborted")

CommitJustified ==
    /\ (\E c \in Coordinators : coordDecision[c] = "commit") =>
         \A r \in RM : rmVote[r] = "yes"
    /\ (\E r \in RM : rmState[r] = "committed") =>
         \A r \in RM : rmVote[r] = "yes"

CurrentPhaseSafety ==
    coordPhase = "decided" =>
      coordDecision[leader] \in {"commit", "abort"}

Safety ==
    /\ TypeOK
    /\ VoteStateSafety
    /\ DecisionAgreement
    /\ ParticipantAgreement
    /\ CommitJustified
    /\ CurrentPhaseSafety

Liveness ==
    \A r \in RM : <> (rmState[r] \in {"committed", "aborted"})

StateConstraint == epoch <= MaxEpoch /\ crashes <= MaxCrashes

=============================================================================
