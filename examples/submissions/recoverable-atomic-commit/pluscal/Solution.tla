------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, Integers, FiniteSets

CONSTANTS RM, Primary, Backup, MaxEpoch, MaxCrashes

Coordinators == {Primary, Backup}
Actors == RM \cup Coordinators
Votes == {"none", "yes", "no"}
RMStates == {"working", "prepared", "committed", "aborted"}
Decisions == {"none", "commit", "abort"}
Message == [epoch : 0..MaxEpoch, decision : {"commit", "abort"}, target : RM]

YesCasters == {<<"cast-yes", r>> : r \in RM}
NoCasters == {<<"cast-no", r>> : r \in RM}
Reporters == {<<"report", c, r>> : c \in Coordinators, r \in RM}
CommitDeciders == {<<"decide-commit", c>> : c \in Coordinators}
AbortDeciders == {<<"decide-abort", c>> : c \in Coordinators}
Announcers == {<<"announce", c, r>> : c \in Coordinators, r \in RM}
Appliers ==
    {<<"apply", r, d>> : r \in RM, d \in {"commit", "abort"}}
Crashers == {<<"crash", a>> : a \in Actors}
Recoverers == {<<"recover", a>> : a \in Actors}
Promoters == {<<"promote", c>> : c \in Coordinators}

EmptyVotes == [r \in RM |-> "none"]
WorkingStates == [r \in RM |-> "working"]

(* --algorithm RecoverableAtomicCommit {
variables
  up = [a \in Actors |-> TRUE],
  epoch = 0,
  leader = Primary,
  coordPhase = "collecting",
  rmVote = EmptyVotes,
  rmState = WorkingStates,
  reports = {},
  observedVote = EmptyVotes,
  observedState = WorkingStates,
  coordDecision = [c \in Coordinators |-> "none"],
  messages = {},
  crashes = 0;

define {
  CommitEvidence ==
      \/ /\ reports = RM
         /\ \A r \in RM : observedVote[r] = "yes"
      \/ \E r \in reports : observedState[r] = "committed"

  AbortEvidence ==
      /\ reports = RM
      /\ ~(\E r \in RM : observedState[r] = "committed")
      /\ \E r \in RM :
           observedVote[r] = "no" \/ observedState[r] = "aborted"
}

fair process (YesCaster \in YesCasters) {
CastYesLoop:
  while (TRUE) {
    await up[self[2]]
          /\ rmVote[self[2]] = "none"
          /\ rmState[self[2]] = "working";
    rmVote[self[2]] := "yes" ||
    rmState[self[2]] := "prepared";
  };
}

fair process (NoCaster \in NoCasters) {
CastNoLoop:
  while (TRUE) {
    await up[self[2]]
          /\ rmVote[self[2]] = "none"
          /\ rmState[self[2]] = "working";
    rmVote[self[2]] := "no" ||
    rmState[self[2]] := "aborted";
  };
}

fair+ process (Reporter \in Reporters) {
ReportStateLoop:
  while (TRUE) {
    await self[2] = leader
          /\ up[self[2]]
          /\ up[self[3]]
          /\ coordPhase = "collecting"
          /\ (self[3] \notin reports
              \/ observedVote[self[3]] # rmVote[self[3]]
              \/ observedState[self[3]] # rmState[self[3]]);
    reports := reports \cup {self[3]} ||
    observedVote[self[3]] := rmVote[self[3]] ||
    observedState[self[3]] := rmState[self[3]];
  };
}

fair process (CommitDecider \in CommitDeciders) {
DecideCommitLoop:
  while (TRUE) {
    await self[2] = leader
          /\ up[self[2]]
          /\ coordPhase = "collecting"
          /\ CommitEvidence
          /\ coordDecision[self[2]] = "none";
    coordDecision[self[2]] := "commit" ||
    coordPhase := "decided";
  };
}

fair process (AbortDecider \in AbortDeciders) {
DecideAbortLoop:
  while (TRUE) {
    await self[2] = leader
          /\ up[self[2]]
          /\ coordPhase = "collecting"
          /\ AbortEvidence
          /\ coordDecision[self[2]] = "none";
    coordDecision[self[2]] := "abort" ||
    coordPhase := "decided";
  };
}

fair process (Announcer \in Announcers) {
AnnounceLoop:
  while (TRUE) {
    await self[2] = leader
          /\ up[self[2]]
          /\ up[self[3]]
          /\ coordPhase = "decided"
          /\ coordDecision[self[2]] \in {"commit", "abort"}
          /\ [epoch |-> epoch,
              decision |-> coordDecision[self[2]],
              target |-> self[3]] \notin messages;
    messages :=
      messages \cup
        {[epoch |-> epoch,
          decision |-> coordDecision[self[2]],
          target |-> self[3]]};
  };
}

fair process (Applier \in Appliers) {
ApplyDecisionLoop:
  while (TRUE) {
    await up[self[2]]
          /\ \E message \in messages :
               /\ message.target = self[2]
               /\ message.decision = self[3];
    if (self[3] = "commit") {
      await rmState[self[2]] = "prepared";
      rmState[self[2]] := "committed";
    } else {
      await rmState[self[2]] \in {"working", "prepared"};
      rmState[self[2]] := "aborted";
    };
  };
}

process (Crasher \in Crashers) {
CrashLoop:
  while (TRUE) {
    await up[self[2]] /\ crashes < MaxCrashes;
    up[self[2]] := FALSE ||
    crashes := crashes + 1;
    if (self[2] = leader /\ coordDecision[leader] = "none") {
      coordPhase := "collecting" ||
      reports := {} ||
      observedVote := EmptyVotes ||
      observedState := WorkingStates;
    };
  };
}

fair process (Recoverer \in Recoverers) {
RecoverLoop:
  while (TRUE) {
    await ~up[self[2]];
    up[self[2]] := TRUE;
  };
}

fair+ process (Promoter \in Promoters) {
PromoteLoop:
  while (TRUE) {
    await self[2] # leader
          /\ up[self[2]]
          /\ ~up[leader]
          /\ epoch < MaxEpoch;
    epoch := epoch + 1 ||
    leader := self[2] ||
    coordPhase :=
      IF coordDecision[self[2]] = "none" THEN "collecting" ELSE "decided" ||
    reports := {} ||
    observedVote := EmptyVotes ||
    observedState := WorkingStates;
  };
}
} *)
\* BEGIN TRANSLATION (chksum(pcal) = "b825c28c" /\ chksum(tla) = "c47b1faf")
VARIABLES up, epoch, leader, coordPhase, rmVote, rmState, reports, 
          observedVote, observedState, coordDecision, messages, crashes

(* define statement *)
CommitEvidence ==
    \/ /\ reports = RM
       /\ \A r \in RM : observedVote[r] = "yes"
    \/ \E r \in reports : observedState[r] = "committed"

AbortEvidence ==
    /\ reports = RM
    /\ ~(\E r \in RM : observedState[r] = "committed")
    /\ \E r \in RM :
         observedVote[r] = "no" \/ observedState[r] = "aborted"


vars == << up, epoch, leader, coordPhase, rmVote, rmState, reports, 
           observedVote, observedState, coordDecision, messages, crashes >>

ProcSet == (YesCasters) \cup (NoCasters) \cup (Reporters) \cup (CommitDeciders) \cup (AbortDeciders) \cup (Announcers) \cup (Appliers) \cup (Crashers) \cup (Recoverers) \cup (Promoters)

Init == (* Global variables *)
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

YesCaster(self) == /\ up[self[2]]
                      /\ rmVote[self[2]] = "none"
                      /\ rmState[self[2]] = "working"
                   /\ /\ rmState' = [rmState EXCEPT ![self[2]] = "prepared"]
                      /\ rmVote' = [rmVote EXCEPT ![self[2]] = "yes"]
                   /\ UNCHANGED << up, epoch, leader, coordPhase, reports, 
                                   observedVote, observedState, coordDecision, 
                                   messages, crashes >>

NoCaster(self) == /\ up[self[2]]
                     /\ rmVote[self[2]] = "none"
                     /\ rmState[self[2]] = "working"
                  /\ /\ rmState' = [rmState EXCEPT ![self[2]] = "aborted"]
                     /\ rmVote' = [rmVote EXCEPT ![self[2]] = "no"]
                  /\ UNCHANGED << up, epoch, leader, coordPhase, reports, 
                                  observedVote, observedState, coordDecision, 
                                  messages, crashes >>

Reporter(self) == /\ self[2] = leader
                     /\ up[self[2]]
                     /\ up[self[3]]
                     /\ coordPhase = "collecting"
                     /\ (self[3] \notin reports
                         \/ observedVote[self[3]] # rmVote[self[3]]
                         \/ observedState[self[3]] # rmState[self[3]])
                  /\ /\ observedState' = [observedState EXCEPT ![self[3]] = rmState[self[3]]]
                     /\ observedVote' = [observedVote EXCEPT ![self[3]] = rmVote[self[3]]]
                     /\ reports' = (reports \cup {self[3]})
                  /\ UNCHANGED << up, epoch, leader, coordPhase, rmVote, 
                                  rmState, coordDecision, messages, crashes >>

CommitDecider(self) == /\ self[2] = leader
                          /\ up[self[2]]
                          /\ coordPhase = "collecting"
                          /\ CommitEvidence
                          /\ coordDecision[self[2]] = "none"
                       /\ /\ coordDecision' = [coordDecision EXCEPT ![self[2]] = "commit"]
                          /\ coordPhase' = "decided"
                       /\ UNCHANGED << up, epoch, leader, rmVote, rmState, 
                                       reports, observedVote, observedState, 
                                       messages, crashes >>

AbortDecider(self) == /\ self[2] = leader
                         /\ up[self[2]]
                         /\ coordPhase = "collecting"
                         /\ AbortEvidence
                         /\ coordDecision[self[2]] = "none"
                      /\ /\ coordDecision' = [coordDecision EXCEPT ![self[2]] = "abort"]
                         /\ coordPhase' = "decided"
                      /\ UNCHANGED << up, epoch, leader, rmVote, rmState, 
                                      reports, observedVote, observedState, 
                                      messages, crashes >>

Announcer(self) == /\ self[2] = leader
                      /\ up[self[2]]
                      /\ up[self[3]]
                      /\ coordPhase = "decided"
                      /\ coordDecision[self[2]] \in {"commit", "abort"}
                      /\ [epoch |-> epoch,
                          decision |-> coordDecision[self[2]],
                          target |-> self[3]] \notin messages
                   /\ messages' = (messages \cup
                                     {[epoch |-> epoch,
                                       decision |-> coordDecision[self[2]],
                                       target |-> self[3]]})
                   /\ UNCHANGED << up, epoch, leader, coordPhase, rmVote, 
                                   rmState, reports, observedVote, 
                                   observedState, coordDecision, crashes >>

Applier(self) == /\ up[self[2]]
                    /\ \E message \in messages :
                         /\ message.target = self[2]
                         /\ message.decision = self[3]
                 /\ IF self[3] = "commit"
                       THEN /\ rmState[self[2]] = "prepared"
                            /\ rmState' = [rmState EXCEPT ![self[2]] = "committed"]
                       ELSE /\ rmState[self[2]] \in {"working", "prepared"}
                            /\ rmState' = [rmState EXCEPT ![self[2]] = "aborted"]
                 /\ UNCHANGED << up, epoch, leader, coordPhase, rmVote, 
                                 reports, observedVote, observedState, 
                                 coordDecision, messages, crashes >>

Crasher(self) == /\ up[self[2]] /\ crashes < MaxCrashes
                 /\ /\ crashes' = crashes + 1
                    /\ up' = [up EXCEPT ![self[2]] = FALSE]
                 /\ IF self[2] = leader /\ coordDecision[leader] = "none"
                       THEN /\ /\ coordPhase' = "collecting"
                               /\ observedState' = WorkingStates
                               /\ observedVote' = EmptyVotes
                               /\ reports' = {}
                       ELSE /\ TRUE
                            /\ UNCHANGED << coordPhase, reports, observedVote, 
                                            observedState >>
                 /\ UNCHANGED << epoch, leader, rmVote, rmState, coordDecision, 
                                 messages >>

Recoverer(self) == /\ ~up[self[2]]
                   /\ up' = [up EXCEPT ![self[2]] = TRUE]
                   /\ UNCHANGED << epoch, leader, coordPhase, rmVote, rmState, 
                                   reports, observedVote, observedState, 
                                   coordDecision, messages, crashes >>

Promoter(self) == /\ self[2] # leader
                     /\ up[self[2]]
                     /\ ~up[leader]
                     /\ epoch < MaxEpoch
                  /\ /\ coordPhase' = (IF coordDecision[self[2]] = "none" THEN "collecting" ELSE "decided")
                     /\ epoch' = epoch + 1
                     /\ leader' = self[2]
                     /\ observedState' = WorkingStates
                     /\ observedVote' = EmptyVotes
                     /\ reports' = {}
                  /\ UNCHANGED << up, rmVote, rmState, coordDecision, messages, 
                                  crashes >>

Next == (\E self \in YesCasters: YesCaster(self))
           \/ (\E self \in NoCasters: NoCaster(self))
           \/ (\E self \in Reporters: Reporter(self))
           \/ (\E self \in CommitDeciders: CommitDecider(self))
           \/ (\E self \in AbortDeciders: AbortDecider(self))
           \/ (\E self \in Announcers: Announcer(self))
           \/ (\E self \in Appliers: Applier(self))
           \/ (\E self \in Crashers: Crasher(self))
           \/ (\E self \in Recoverers: Recoverer(self))
           \/ (\E self \in Promoters: Promoter(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in YesCasters : WF_vars(YesCaster(self))
        /\ \A self \in NoCasters : WF_vars(NoCaster(self))
        /\ \A self \in Reporters : SF_vars(Reporter(self))
        /\ \A self \in CommitDeciders : WF_vars(CommitDecider(self))
        /\ \A self \in AbortDeciders : WF_vars(AbortDecider(self))
        /\ \A self \in Announcers : WF_vars(Announcer(self))
        /\ \A self \in Appliers : WF_vars(Applier(self))
        /\ \A self \in Recoverers : WF_vars(Recoverer(self))
        /\ \A self \in Promoters : SF_vars(Promoter(self))

\* END TRANSLATION 

\* The pinned PlusCal translator inserts the executable state machine here.
\* Public wrappers below project generated process identifiers onto the exact
\* evaluator-visible action signatures.

Vars == vars

CastYes(rm) ==
    rm \in RM /\ YesCaster(<<"cast-yes", rm>>)

CastNo(rm) ==
    rm \in RM /\ NoCaster(<<"cast-no", rm>>)

ReportState(coordinator, rm) ==
    /\ coordinator \in Coordinators
    /\ rm \in RM
    /\ Reporter(<<"report", coordinator, rm>>)

DecideCommit(coordinator) ==
    coordinator \in Coordinators /\
    CommitDecider(<<"decide-commit", coordinator>>)

DecideAbort(coordinator) ==
    coordinator \in Coordinators /\
    AbortDecider(<<"decide-abort", coordinator>>)

Announce(coordinator, rm) ==
    /\ coordinator \in Coordinators
    /\ rm \in RM
    /\ Announcer(<<"announce", coordinator, rm>>)

ApplyDecision(rm, decision) ==
    /\ rm \in RM
    /\ decision \in {"commit", "abort"}
    /\ Applier(<<"apply", rm, decision>>)

Crash(actor) ==
    actor \in Actors /\ Crasher(<<"crash", actor>>)

Recover(actor) ==
    actor \in Actors /\ Recoverer(<<"recover", actor>>)

Promote(coordinator) ==
    coordinator \in Coordinators /\
    Promoter(<<"promote", coordinator>>)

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
