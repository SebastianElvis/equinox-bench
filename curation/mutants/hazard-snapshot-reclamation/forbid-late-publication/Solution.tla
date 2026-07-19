----------------------------- MODULE Solution -----------------------------
EXTENDS FiniteSets

CONSTANTS Thread, Node, Null, InitialHead
ASSUME /\ Thread # {} /\ Node # {}
       /\ Null \notin Node /\ InitialHead \in Node

VARIABLES head, phase, observed, hazard, retired, freed, scanProtected

vars == <<head, phase, observed, hazard, retired, freed, scanProtected>>
Control == {"idle", "reading", "validating", "using", "retiring", "scanning"}

Init ==
    /\ head = InitialHead
    /\ phase = [t \in Thread |-> "idle"]
    /\ observed = [t \in Thread |-> Null]
    /\ hazard = [t \in Thread |-> Null]
    /\ retired = {}
    /\ freed = {}
    /\ scanProtected = [t \in Thread |-> {}]

BeginRead(t) ==
    /\ phase[t] = "idle" /\ head # Null
    /\ observed' = [observed EXCEPT ![t] = head]
    /\ phase' = [phase EXCEPT ![t] = "reading"]
    /\ UNCHANGED <<head, hazard, retired, freed, scanProtected>>

Publish(t) ==
    /\ phase[t] = "reading"
    /\ observed[t] \notin freed
    /\ hazard' = [hazard EXCEPT ![t] = observed[t]]
    /\ phase' = [phase EXCEPT ![t] = "validating"]
    /\ UNCHANGED <<head, observed, retired, freed, scanProtected>>

ValidateSuccess(t) ==
    /\ phase[t] = "validating" /\ head = observed[t]
    /\ phase' = [phase EXCEPT ![t] = "using"]
    /\ UNCHANGED <<head, observed, hazard, retired, freed, scanProtected>>

ValidateRetry(t) ==
    /\ phase[t] = "validating" /\ head # observed[t]
    /\ phase' = [phase EXCEPT ![t] = "idle"]
    /\ observed' = [observed EXCEPT ![t] = Null]
    /\ hazard' = [hazard EXCEPT ![t] = Null]
    /\ UNCHANGED <<head, retired, freed, scanProtected>>

FinishUse(t) ==
    /\ phase[t] = "using"
    /\ phase' = [phase EXCEPT ![t] = "idle"]
    /\ observed' = [observed EXCEPT ![t] = Null]
    /\ hazard' = [hazard EXCEPT ![t] = Null]
    /\ UNCHANGED <<head, retired, freed, scanProtected>>

Retire(t) ==
    /\ phase[t] = "idle" /\ head # Null
    /\ observed' = [observed EXCEPT ![t] = head]
    /\ retired' = retired \cup {head}
    /\ head' = Null
    /\ phase' = [phase EXCEPT ![t] = "retiring"]
    /\ UNCHANGED <<hazard, freed, scanProtected>>

CurrentProtected == {hazard[t] : t \in Thread} \ {Null}

BeginScan(t) ==
    /\ phase[t] = "retiring"
    /\ scanProtected' = [scanProtected EXCEPT ![t] = CurrentProtected]
    /\ phase' = [phase EXCEPT ![t] = "scanning"]
    /\ UNCHANGED <<head, observed, hazard, retired, freed>>

Reclaim(t, n) ==
    /\ phase[t] = "scanning"
    /\ n \in retired \ freed
    /\ n \notin scanProtected[t]
    /\ freed' = freed \cup {n}
    /\ UNCHANGED <<head, phase, observed, hazard, retired, scanProtected>>

FinishScan(t) ==
    /\ phase[t] = "scanning"
    /\ retired \ (freed \cup scanProtected[t]) = {}
    /\ phase' = [phase EXCEPT ![t] = IF retired = freed THEN "idle" ELSE "retiring"]
    /\ observed' = [observed EXCEPT
                       ![t] = IF retired = freed THEN Null ELSE @]
    /\ scanProtected' = [scanProtected EXCEPT ![t] = {}]
    /\ UNCHANGED <<head, hazard, retired, freed>>

Quiesce ==
    /\ head = Null /\ retired = freed
    /\ \A t \in Thread : phase[t] = "idle"
    /\ UNCHANGED vars

Next ==
    \/ \E t \in Thread : BeginRead(t) \/ Publish(t)
                         \/ ValidateSuccess(t) \/ ValidateRetry(t)
                         \/ FinishUse(t) \/ Retire(t) \/ BeginScan(t)
                         \/ FinishScan(t)
    \/ \E t \in Thread, n \in Node : Reclaim(t, n)
    \/ Quiesce

Fairness ==
    /\ \A t \in Thread : WF_vars(BeginScan(t)) /\ WF_vars(FinishScan(t))
    /\ \A t \in Thread, n \in Node : WF_vars(Reclaim(t, n))

Spec == Init /\ [][Next]_vars /\ Fairness

TypeOK ==
    /\ head \in Node \cup {Null}
    /\ phase \in [Thread -> Control]
    /\ observed \in [Thread -> Node \cup {Null}]
    /\ hazard \in [Thread -> Node \cup {Null}]
    /\ retired \subseteq Node /\ freed \subseteq retired
    /\ scanProtected \in [Thread -> SUBSET Node]

MemorySafe ==
    \A t \in Thread :
      phase[t] = "using" =>
        /\ observed[t] \in Node \ freed
        /\ hazard[t] = observed[t]

Safety == TypeOK /\ MemorySafe /\ freed \subseteq retired

ActiveReclaimerProgress ==
    \A t \in Thread :
      [](/\ phase[t] \in {"retiring", "scanning"}
         /\ <>[](\A n \in retired :
                    \A u \in Thread : hazard[u] # n)
         => <>(phase[t] = "idle"))

EventuallyUnprotectedFreed ==
    \A n \in Node :
      [](/\ n \in retired
         /\ <>[](\A t \in Thread : hazard[t] # n)
         => <>(n \in freed))

Liveness == ActiveReclaimerProgress /\ EventuallyUnprotectedFreed

=============================================================================
