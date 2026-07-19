----------------------------- MODULE Solution -----------------------------
EXTENDS FiniteSets, TLC
CONSTANT RM
ASSUME RM # {}

Prep(r) == [type |-> "Prepared", rm |-> r]
CommitMsg == [type |-> "Commit"]
AbortMsg == [type |-> "Abort"]
Message == {Prep(r) : r \in RM} \cup {CommitMsg, AbortMsg}

(* --algorithm TwoPhaseCommit {
variables rmState = [r \in RM |-> "working"],
          tmState = "init",
          tmPrepared = {},
          msgs = {},
          candidateTag = 0;

process (Dispatcher = "dispatcher") {
Loop:
  while (TRUE) {
    either {
      with (r \in RM) {
        await tmState = "init" /\ Prep(r) \in msgs;
        tmPrepared := tmPrepared \cup {r};
      };
    } or {
      await tmState = "init" /\ tmPrepared = RM;
      tmState := "committed";
      msgs := msgs \cup {CommitMsg};
    } or {
      await tmState = "init";
      tmState := "aborted";
      msgs := msgs \cup {AbortMsg};
    } or {
      with (r \in RM) {
        await rmState[r] = "working";
        rmState[r] := "prepared";
        msgs := msgs \cup {Prep(r)};
      };
    } or {
      with (r \in RM) {
        await rmState[r] = "working";
        rmState[r] := "aborted";
      };
    } or {
      with (r \in RM) {
        await CommitMsg \in msgs;
        rmState[r] := "committed";
      };
    } or {
      with (r \in RM) {
        await AbortMsg \in msgs;
        rmState[r] := "aborted";
      };
    };
  };
}
} *)
\* BEGIN TRANSLATION
VARIABLES rmState, tmState, tmPrepared, msgs, candidateTag

vars == << rmState, tmState, tmPrepared, msgs, candidateTag >>

ProcSet == {"dispatcher"}

Init == (* Global variables *)
        /\ rmState = [r \in RM |-> "working"]
        /\ tmState = "init"
        /\ tmPrepared = {}
        /\ msgs = {}
        /\ candidateTag = 0

Dispatcher == /\ \/ /\ \E r \in RM:
                         /\ tmState = "init" /\ Prep(r) \in msgs
                         /\ tmPrepared' = (tmPrepared \cup {r})
                    /\ UNCHANGED <<rmState, tmState, msgs>>
                 \/ /\ tmState = "init" /\ tmPrepared = RM
                    /\ tmState' = "committed"
                    /\ msgs' = (msgs \cup {CommitMsg})
                    /\ UNCHANGED <<rmState, tmPrepared>>
                 \/ /\ tmState = "init"
                    /\ tmState' = "aborted"
                    /\ msgs' = (msgs \cup {AbortMsg})
                    /\ UNCHANGED <<rmState, tmPrepared>>
                 \/ /\ \E r \in RM:
                         /\ rmState[r] = "working"
                         /\ rmState' = [rmState EXCEPT ![r] = "prepared"]
                         /\ msgs' = (msgs \cup {Prep(r)})
                    /\ UNCHANGED <<tmState, tmPrepared>>
                 \/ /\ \E r \in RM:
                         /\ rmState[r] = "working"
                         /\ rmState' = [rmState EXCEPT ![r] = "aborted"]
                    /\ UNCHANGED <<tmState, tmPrepared, msgs>>
                 \/ /\ \E r \in RM:
                         /\ CommitMsg \in msgs
                         /\ rmState' = [rmState EXCEPT ![r] = "committed"]
                    /\ UNCHANGED <<tmState, tmPrepared, msgs>>
                 \/ /\ \E r \in RM:
                         /\ AbortMsg \in msgs
                         /\ rmState' = [rmState EXCEPT ![r] = "aborted"]
                    /\ UNCHANGED <<tmState, tmPrepared, msgs>>
              /\ UNCHANGED candidateTag

Next == Dispatcher

Spec == Init /\ [][Next]_vars

\* END TRANSLATION

TMRcvPrepared(r) ==
  /\ r \in RM /\ tmState = "init" /\ Prep(r) \in msgs
  /\ tmPrepared' = tmPrepared \cup {r}
  /\ UNCHANGED <<rmState, tmState, msgs, candidateTag>>
TMCommit ==
  /\ tmState = "init" /\ tmPrepared = RM
  /\ tmState' = "committed" /\ msgs' = msgs \cup {CommitMsg}
  /\ UNCHANGED <<rmState, tmPrepared, candidateTag>>
TMAbort ==
  /\ tmState = "init" /\ tmState' = "aborted"
  /\ msgs' = msgs \cup {AbortMsg}
  /\ UNCHANGED <<rmState, tmPrepared, candidateTag>>
RMPrepare(r) ==
  /\ r \in RM /\ rmState[r] = "working"
  /\ rmState' = [rmState EXCEPT ![r] = "prepared"]
  /\ msgs' = msgs \cup {Prep(r)}
  /\ UNCHANGED <<tmState, tmPrepared, candidateTag>>
RMChooseToAbort(r) ==
  /\ r \in RM /\ rmState[r] = "working"
  /\ rmState' = [rmState EXCEPT ![r] = "aborted"]
  /\ UNCHANGED <<tmState, tmPrepared, msgs, candidateTag>>
RMRcvCommitMsg(r) ==
  /\ r \in RM /\ CommitMsg \in msgs
  /\ rmState' = [rmState EXCEPT ![r] = "committed"]
  /\ UNCHANGED <<tmState, tmPrepared, msgs, candidateTag>>
RMRcvAbortMsg(r) ==
  /\ r \in RM /\ AbortMsg \in msgs
  /\ rmState' = [rmState EXCEPT ![r] = "aborted"]
  /\ UNCHANGED <<tmState, tmPrepared, msgs, candidateTag>>

TypeOK ==
  /\ rmState \in [RM -> {"working", "prepared", "committed", "aborted"}]
  /\ tmState \in {"init", "committed", "aborted"}
  /\ tmPrepared \subseteq RM /\ msgs \subseteq Message /\ candidateTag = 0
Consistent ==
  \A r1, r2 \in RM :
    ~(rmState[r1] = "committed" /\ rmState[r2] = "aborted")
Provenance ==
  /\ \A r \in tmPrepared : Prep(r) \in msgs
  /\ \A r \in RM :
       rmState[r] \in {"prepared", "committed"} => Prep(r) \in msgs
  /\ tmState = "committed" => /\ tmPrepared = RM /\ CommitMsg \in msgs
  /\ tmState = "aborted" => AbortMsg \in msgs
  /\ CommitMsg \in msgs <=> tmState = "committed"
  /\ AbortMsg \in msgs <=> tmState = "aborted"
  /\ \A r \in RM : rmState[r] = "committed" => CommitMsg \in msgs
Safety == TypeOK /\ Consistent /\ Provenance
Liveness == TRUE
StateConstraint == TRUE
=============================================================================
