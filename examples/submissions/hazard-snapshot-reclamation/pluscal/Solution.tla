----------------------------- MODULE Solution -----------------------------
EXTENDS FiniteSets

CONSTANTS Thread, Node, Null, InitialHead
ASSUME /\ Thread # {} /\ Node # {}
       /\ Null \notin Node /\ InitialHead \in Node

UnfairActors == {"unfair"}
BeginScanners == {"begin"} \X Thread
FinishScanners == {"finish"} \X Thread
Reclaimers == {<<"reclaim", t, n>> : t \in Thread, n \in Node}

(* --algorithm HazardSnapshot {
variables head = InitialHead,
          phase = [t \in Thread |-> "idle"],
          observed = [t \in Thread |-> Null],
          hazard = [t \in Thread |-> Null],
          retired = {},
          freed = {},
          scanProtected = [t \in Thread |-> {}];

process (Unfair = "unfair") {
Loop:
  while (TRUE) {
    either {
      with (t \in Thread) {
        await phase[t] = "idle" /\ head # Null;
        observed[t] := head;
        phase[t] := "reading";
      };
    } or {
      with (t \in Thread) {
        await phase[t] = "reading";
        hazard[t] := observed[t];
        phase[t] := "validating";
      };
    } or {
      with (t \in Thread) {
        await phase[t] = "validating" /\ head = observed[t];
        phase[t] := "using";
      };
    } or {
      with (t \in Thread) {
        await phase[t] = "validating" /\ head # observed[t];
        phase[t] := "idle";
        observed[t] := Null;
        hazard[t] := Null;
      };
    } or {
      with (t \in Thread) {
        await phase[t] = "using";
        phase[t] := "idle";
        observed[t] := Null;
        hazard[t] := Null;
      };
    } or {
      with (t \in Thread) {
        await phase[t] = "idle" /\ head # Null;
        observed[t] := head;
        retired := retired \cup {head};
        head := Null;
        phase[t] := "retiring";
      };
    };
  };
}

fair process (BeginScanner \in BeginScanners) {
BeginScanLoop:
  while (TRUE) {
    await phase[self[2]] = "retiring";
    scanProtected[self[2]] :=
      {hazard[u] : u \in Thread} \ {Null};
    phase[self[2]] := "scanning";
  };
}

fair process (FinishScanner \in FinishScanners) {
FinishScanLoop:
  while (TRUE) {
    await phase[self[2]] = "scanning"
          /\ retired \ (freed \cup scanProtected[self[2]]) = {};
    if (retired = freed) {
      phase[self[2]] := "idle";
      observed[self[2]] := Null;
    } else {
      phase[self[2]] := "retiring";
    };
    scanProtected[self[2]] := {};
  };
}

fair process (Reclaimer \in Reclaimers) {
ReclaimLoop:
  while (TRUE) {
    await phase[self[2]] = "scanning"
          /\ self[3] \in retired \ freed
          /\ self[3] \notin scanProtected[self[2]];
    freed := freed \cup {self[3]};
  };
}
} *)
\* BEGIN TRANSLATION
VARIABLES head, phase, observed, hazard, retired, freed, scanProtected

vars == << head, phase, observed, hazard, retired, freed, scanProtected >>

ProcSet == {"unfair"} \cup (BeginScanners) \cup (FinishScanners) \cup (Reclaimers)

Init == (* Global variables *)
        /\ head = InitialHead
        /\ phase = [t \in Thread |-> "idle"]
        /\ observed = [t \in Thread |-> Null]
        /\ hazard = [t \in Thread |-> Null]
        /\ retired = {}
        /\ freed = {}
        /\ scanProtected = [t \in Thread |-> {}]

Unfair == /\ \/ /\ \E t \in Thread:
                     /\ phase[t] = "idle" /\ head # Null
                     /\ observed' = [observed EXCEPT ![t] = head]
                     /\ phase' = [phase EXCEPT ![t] = "reading"]
                /\ UNCHANGED <<head, hazard, retired>>
             \/ /\ \E t \in Thread:
                     /\ phase[t] = "reading"
                     /\ hazard' = [hazard EXCEPT ![t] = observed[t]]
                     /\ phase' = [phase EXCEPT ![t] = "validating"]
                /\ UNCHANGED <<head, observed, retired>>
             \/ /\ \E t \in Thread:
                     /\ phase[t] = "validating" /\ head = observed[t]
                     /\ phase' = [phase EXCEPT ![t] = "using"]
                /\ UNCHANGED <<head, observed, hazard, retired>>
             \/ /\ \E t \in Thread:
                     /\ phase[t] = "validating" /\ head # observed[t]
                     /\ phase' = [phase EXCEPT ![t] = "idle"]
                     /\ observed' = [observed EXCEPT ![t] = Null]
                     /\ hazard' = [hazard EXCEPT ![t] = Null]
                /\ UNCHANGED <<head, retired>>
             \/ /\ \E t \in Thread:
                     /\ phase[t] = "using"
                     /\ phase' = [phase EXCEPT ![t] = "idle"]
                     /\ observed' = [observed EXCEPT ![t] = Null]
                     /\ hazard' = [hazard EXCEPT ![t] = Null]
                /\ UNCHANGED <<head, retired>>
             \/ /\ \E t \in Thread:
                     /\ phase[t] = "idle" /\ head # Null
                     /\ observed' = [observed EXCEPT ![t] = head]
                     /\ retired' = (retired \cup {head})
                     /\ head' = Null
                     /\ phase' = [phase EXCEPT ![t] = "retiring"]
                /\ UNCHANGED hazard
          /\ UNCHANGED << freed, scanProtected >>

BeginScanner(self) == /\ phase[self[2]] = "retiring"
                      /\ scanProtected' = [scanProtected EXCEPT ![self[2]] = {hazard[u] : u \in Thread} \ {Null}]
                      /\ phase' = [phase EXCEPT ![self[2]] = "scanning"]
                      /\ UNCHANGED << head, observed, hazard, retired, freed >>

FinishScanner(self) == /\ phase[self[2]] = "scanning"
                          /\ retired \ (freed \cup scanProtected[self[2]]) = {}
                       /\ IF retired = freed
                             THEN /\ phase' = [phase EXCEPT ![self[2]] = "idle"]
                                  /\ observed' = [observed EXCEPT ![self[2]] = Null]
                             ELSE /\ phase' = [phase EXCEPT ![self[2]] = "retiring"]
                                  /\ UNCHANGED observed
                       /\ scanProtected' = [scanProtected EXCEPT ![self[2]] = {}]
                       /\ UNCHANGED << head, hazard, retired, freed >>

Reclaimer(self) == /\ phase[self[2]] = "scanning"
                      /\ self[3] \in retired \ freed
                      /\ self[3] \notin scanProtected[self[2]]
                   /\ freed' = (freed \cup {self[3]})
                   /\ UNCHANGED << head, phase, observed, hazard, retired, 
                                   scanProtected >>

Next == Unfair
           \/ (\E self \in BeginScanners: BeginScanner(self))
           \/ (\E self \in FinishScanners: FinishScanner(self))
           \/ (\E self \in Reclaimers: Reclaimer(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in BeginScanners : WF_vars(BeginScanner(self))
        /\ \A self \in FinishScanners : WF_vars(FinishScanner(self))
        /\ \A self \in Reclaimers : WF_vars(Reclaimer(self))

\* END TRANSLATION

Control == {"idle", "reading", "validating", "using", "retiring", "scanning"}

BeginRead(t) ==
    /\ phase[t] = "idle" /\ head # Null
    /\ observed' = [observed EXCEPT ![t] = head]
    /\ phase' = [phase EXCEPT ![t] = "reading"]
    /\ UNCHANGED <<head, hazard, retired, freed, scanProtected>>

Publish(t) ==
    /\ phase[t] = "reading"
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
