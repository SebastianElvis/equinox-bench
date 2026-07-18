------------------------------ MODULE Check ------------------------------
EXTENDS Solution

CriticalExists == \E p \in Proc : pc[p] = "critical"
WaitingExists == \E p \in Proc : pc[p] = "waiting"
TokenMoved == token # CHOOSE p \in Proc : TRUE

NoCritical == ~CriticalExists
NoWaiting == ~WaitingExists
TokenNeverMoved == ~TokenMoved

HiddenSafety ==
    /\ \A p \in Proc : pc[p] \in {"idle", "waiting", "critical"}
    /\ token \in Proc
    /\ \A p, q \in Proc : (pc[p] = "critical" /\ pc[q] = "critical") => p = q
    /\ \A p \in Proc : pc[p] = "critical" => token = p

HiddenLiveness ==
    \A p \in Proc : (pc[p] = "waiting") ~> (pc[p] = "critical")

=============================================================================
