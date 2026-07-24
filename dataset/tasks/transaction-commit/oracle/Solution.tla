----------------------------- MODULE Solution -----------------------------
EXTENDS FiniteSets, TLC
CONSTANT RM
ASSUME RM # {}
Prep(r) == [type |-> "Prepared", rm |-> r]
CommitMsg == [type |-> "Commit"]
AbortMsg == [type |-> "Abort"]
Message == {Prep(r) : r \in RM} \cup {CommitMsg, AbortMsg}
VARIABLES rmState, tmState, tmPrepared, msgs, oracleTag
vars == <<rmState, tmState, tmPrepared, msgs, oracleTag>>
Init ==
  /\ rmState = [r \in RM |-> "working"]
  /\ tmState = "init" /\ tmPrepared = {} /\ msgs = {} /\ oracleTag = 0
TMRcvPrepared(r) ==
  /\ r \in RM /\ tmState = "init" /\ Prep(r) \in msgs
  /\ tmPrepared' = tmPrepared \cup {r}
  /\ UNCHANGED <<rmState, tmState, msgs, oracleTag>>
TMCommit ==
  /\ tmState = "init" /\ tmPrepared = RM
  /\ tmState' = "committed" /\ msgs' = msgs \cup {CommitMsg}
  /\ UNCHANGED <<rmState, tmPrepared, oracleTag>>
TMAbort ==
  /\ tmState = "init" /\ tmState' = "aborted"
  /\ msgs' = msgs \cup {AbortMsg}
  /\ UNCHANGED <<rmState, tmPrepared, oracleTag>>
RMPrepare(r) ==
  /\ r \in RM /\ rmState[r] = "working"
  /\ rmState' = [rmState EXCEPT ![r] = "prepared"]
  /\ msgs' = msgs \cup {Prep(r)}
  /\ UNCHANGED <<tmState, tmPrepared, oracleTag>>
RMChooseToAbort(r) ==
  /\ r \in RM /\ rmState[r] = "working"
  /\ rmState' = [rmState EXCEPT ![r] = "aborted"]
  /\ UNCHANGED <<tmState, tmPrepared, msgs, oracleTag>>
RMRcvCommitMsg(r) ==
  /\ r \in RM /\ CommitMsg \in msgs
  /\ rmState' = [rmState EXCEPT ![r] = "committed"]
  /\ UNCHANGED <<tmState, tmPrepared, msgs, oracleTag>>
RMRcvAbortMsg(r) ==
  /\ r \in RM /\ AbortMsg \in msgs
  /\ rmState' = [rmState EXCEPT ![r] = "aborted"]
  /\ UNCHANGED <<tmState, tmPrepared, msgs, oracleTag>>
Next ==
  \/ TMCommit \/ TMAbort
  \/ \E r \in RM :
       TMRcvPrepared(r) \/ RMPrepare(r) \/ RMChooseToAbort(r)
         \/ RMRcvCommitMsg(r) \/ RMRcvAbortMsg(r)
Spec == Init /\ [][Next]_vars
TypeOK ==
  /\ rmState \in [RM -> {"working", "prepared", "committed", "aborted"}]
  /\ tmState \in {"init", "committed", "aborted"}
  /\ tmPrepared \subseteq RM /\ msgs \subseteq Message /\ oracleTag = 0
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
