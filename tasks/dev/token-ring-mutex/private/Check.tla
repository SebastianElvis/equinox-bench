------------------------------ MODULE Check ------------------------------
EXTENDS Solution

HiddenObs == <<phase, token>>

CriticalExists == \E p \in Proc : phase[p] = "critical"
WaitingExists == \E p \in Proc : phase[p] = "waiting"
TokenMoved == token # CHOOSE p \in Proc : TRUE

NoCritical == ~CriticalExists
NoWaiting == ~WaitingExists
TokenNeverMoved == ~TokenMoved

HiddenSafety ==
    /\ \A p \in Proc : phase[p] \in {"idle", "waiting", "critical"}
    /\ token \in Proc
    /\ \A p, q \in Proc : (phase[p] = "critical" /\ phase[q] = "critical") => p = q
    /\ \A p \in Proc : phase[p] = "critical" => token = p

HiddenLiveness ==
    \A p \in Proc : (phase[p] = "waiting") ~> (phase[p] = "critical")

HiddenRequiredFairness ==
    \A p \in Proc :
        /\ WF_HiddenObs(Enter(p))
        /\ WF_HiddenObs(Exit(p))
        /\ SF_HiddenObs(Pass(p))

=============================================================================
