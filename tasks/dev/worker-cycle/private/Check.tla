------------------------------ MODULE Check ------------------------------
EXTENDS Solution
ReadyExists == \E p \in Proc : phase[p] = "ready"
DoneExists == \E p \in Proc : phase[p] = "done"
NoReady == ~ReadyExists
NoDone == ~DoneExists
HiddenSafety == phase \in [Proc -> {"idle", "ready", "done"}]
HiddenLiveness == \A p \in Proc : (phase[p] = "ready") ~> (phase[p] = "done")
=============================================================================
