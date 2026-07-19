------------------------------ MODULE Check ------------------------------
EXTENDS Solution

HPrep(r) == [type |-> "Prepared", rm |-> r]
HCommit == [type |-> "Commit"]
HAbort == [type |-> "Abort"]
HMessage == {HPrep(r) : r \in RM} \cup {HCommit, HAbort}

HiddenType ==
  /\ rmState \in [RM -> {"working", "prepared", "committed", "aborted"}]
  /\ tmState \in {"init", "committed", "aborted"}
  /\ tmPrepared \subseteq RM
  /\ msgs \subseteq HMessage

HiddenConsistent ==
  \A r1, r2 \in RM :
    ~(rmState[r1] = "committed" /\ rmState[r2] = "aborted")

HiddenProvenance ==
  /\ \A r \in tmPrepared : HPrep(r) \in msgs
  /\ \A r \in RM :
       rmState[r] \in {"prepared", "committed"} => HPrep(r) \in msgs
  /\ tmState = "committed" => /\ tmPrepared = RM /\ HCommit \in msgs
  /\ tmState = "aborted" => HAbort \in msgs
  /\ HCommit \in msgs <=> tmState = "committed"
  /\ HAbort \in msgs <=> tmState = "aborted"
  /\ \A r \in RM : rmState[r] = "committed" => HCommit \in msgs

HiddenSafety == HiddenType /\ HiddenConsistent /\ HiddenProvenance
NoPreparedRM == \A r \in RM : rmState[r] # "prepared"
NoAbortedRM == \A r \in RM : rmState[r] # "aborted"
NoCommittedRM == \A r \in RM : rmState[r] # "committed"
NoTMPrepared == tmPrepared = {}
ManagerUndecided == tmState = "init"
NoPreparedMessage == \A r \in RM : HPrep(r) \notin msgs
=============================================================================
