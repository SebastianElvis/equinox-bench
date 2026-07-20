------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Proc, Value, MaxSend

Phase == {"idle", "recorded", "done"}
Message == [src : Proc, dst : Proc, seq : 1..MaxSend, val : Value]
Marker == [src : Proc, dst : Proc, limit : 0..MaxSend]

(* --algorithm UnorderedCutSnapshot {
variables
  app = [p \in Proc |-> 0],
  sentSeq = [p \in Proc |-> [q \in Proc |-> 0]],
  network = {},
  phase = [p \in Proc |-> "idle"],
  localSnap = [p \in Proc |-> 0],
  postRecord = [p \in Proc |-> [q \in Proc |-> {}]],
  cutKnown = [p \in Proc |-> [q \in Proc |-> FALSE]],
  cut = [p \in Proc |-> [q \in Proc |-> 0]],
  channelSnap = [p \in Proc |-> [q \in Proc |-> {}]],
  markers = {};

define {
  Directed == {d \in Proc \X Proc : d[1] # d[2]}

  OutgoingMarkers(p) ==
      {[src |-> p, dst |-> q, limit |-> sentSeq[p][q]] :
         q \in Proc \ {p}}
}

process (Sender \in
  {<<"send", d[1], d[2], v>> : d \in Directed, v \in Value}) {
SendLoop:
  while (TRUE) {
    await sentSeq[self[2]][self[3]] < MaxSend;
    with (s = sentSeq[self[2]][self[3]] + 1) {
      sentSeq[self[2]][self[3]] := s;
      network := network \cup
        {[src |-> self[2], dst |-> self[3], seq |-> s, val |-> self[4]]};
    };
  };
}

fair process (ApplicationDeliverer \in
  {<<"deliver", d[1], d[2], s>> :
     d \in Directed, s \in 1..MaxSend}) {
DeliverLoop:
  while (TRUE) {
    await \E m \in network :
      m.src = self[2] /\ m.dst = self[3] /\ m.seq = self[4];
    with (m \in {x \in network :
                    x.src = self[2] /\ x.dst = self[3] /\ x.seq = self[4]}) {
      network := network \ {m};
      app[self[3]] := app[self[3]] + 1;
      if (phase[self[3]] # "idle") {
        postRecord[self[3]][self[2]] :=
          postRecord[self[3]][self[2]] \cup {m};
      };
      if (phase[self[3]] # "idle"
          /\ cutKnown[self[3]][self[2]]
          /\ self[4] <= cut[self[3]][self[2]]) {
        channelSnap[self[3]][self[2]] :=
          channelSnap[self[3]][self[2]] \cup {m};
      };
    };
  };
}

process (Starter \in {<<"start", r>> : r \in Proc}) {
StartSnapshotLoop:
  while (TRUE) {
    await \A p \in Proc : phase[p] = "idle";
    phase[self[2]] := "recorded";
    localSnap[self[2]] := app[self[2]];
    markers := markers \cup OutgoingMarkers(self[2]);
  };
}

fair process (CutDeliverer \in
  {<<"cut", d[1], d[2]>> : d \in Directed}) {
DeliverCutLoop:
  while (TRUE) {
    await \E z \in markers : z.src = self[2] /\ z.dst = self[3];
    with (z \in {x \in markers : x.src = self[2] /\ x.dst = self[3]}) {
      with (newlyRecorded = (phase[self[3]] = "idle"),
            prefix = {m \in postRecord[self[3]][self[2]] : m.seq <= z.limit}) {
        markers := (markers \ {z}) \cup
          IF newlyRecorded THEN OutgoingMarkers(self[3]) ELSE {};
        if (newlyRecorded) {
          phase[self[3]] := "recorded";
          localSnap[self[3]] := app[self[3]];
        };
        cutKnown[self[3]][self[2]] := TRUE;
        cut[self[3]][self[2]] := z.limit;
        channelSnap[self[3]][self[2]] := prefix;
      };
    };
  };
}

fair process (Finisher \in {<<"finish", p>> : p \in Proc}) {
FinishSnapshotLoop:
  while (TRUE) {
    await phase[self[2]] = "recorded"
      /\ \A q \in Proc \ {self[2]} :
           cutKnown[self[2]][q]
           /\ \A m \in network :
                ~(m.src = q
                  /\ m.dst = self[2]
                  /\ m.seq <= cut[self[2]][q]);
    phase[self[2]] := "done";
  };
}
} *)

\* BEGIN TRANSLATION
VARIABLES app, sentSeq, network, phase, localSnap, postRecord, cutKnown, cut, 
          channelSnap, markers

(* define statement *)
Directed == {d \in Proc \X Proc : d[1] # d[2]}

OutgoingMarkers(p) ==
    {[src |-> p, dst |-> q, limit |-> sentSeq[p][q]] :
       q \in Proc \ {p}}


vars == << app, sentSeq, network, phase, localSnap, postRecord, cutKnown, cut, 
           channelSnap, markers >>

ProcSet == ({<<"send", d[1], d[2], v>> : d \in Directed, v \in Value}) \cup ({<<"deliver", d[1], d[2], s>> :
                                                                                d \in Directed, s \in 1..MaxSend}) \cup ({<<"start", r>> : r \in Proc}) \cup ({<<"cut", d[1], d[2]>> : d \in Directed}) \cup ({<<"finish", p>> : p \in Proc})

Init == (* Global variables *)
        /\ app = [p \in Proc |-> 0]
        /\ sentSeq = [p \in Proc |-> [q \in Proc |-> 0]]
        /\ network = {}
        /\ phase = [p \in Proc |-> "idle"]
        /\ localSnap = [p \in Proc |-> 0]
        /\ postRecord = [p \in Proc |-> [q \in Proc |-> {}]]
        /\ cutKnown = [p \in Proc |-> [q \in Proc |-> FALSE]]
        /\ cut = [p \in Proc |-> [q \in Proc |-> 0]]
        /\ channelSnap = [p \in Proc |-> [q \in Proc |-> {}]]
        /\ markers = {}

Sender(self) == /\ sentSeq[self[2]][self[3]] < MaxSend
                /\ LET s == sentSeq[self[2]][self[3]] + 1 IN
                     /\ sentSeq' = [sentSeq EXCEPT ![self[2]][self[3]] = s]
                     /\ network' = (         network \cup
                                    {[src |-> self[2], dst |-> self[3], seq |-> s, val |-> self[4]]})
                /\ UNCHANGED << app, phase, localSnap, postRecord, cutKnown, 
                                cut, channelSnap, markers >>

ApplicationDeliverer(self) == /\     \E m \in network :
                                 m.src = self[2] /\ m.dst = self[3] /\ m.seq = self[4]
                              /\ \E m \in {x \in network :
                                              x.src = self[2] /\ x.dst = self[3] /\ x.seq = self[4]}:
                                   /\ network' = network \ {m}
                                   /\ app' = [app EXCEPT ![self[3]] = app[self[3]] + 1]
                                   /\ IF phase[self[3]] # "idle"
                                         THEN /\ postRecord' = [postRecord EXCEPT ![self[3]][self[2]] = postRecord[self[3]][self[2]] \cup {m}]
                                         ELSE /\ TRUE
                                              /\ UNCHANGED postRecord
                                   /\ IF phase[self[3]] # "idle"
                                         /\ cutKnown[self[3]][self[2]]
                                         /\ self[4] <= cut[self[3]][self[2]]
                                         THEN /\ channelSnap' = [channelSnap EXCEPT ![self[3]][self[2]] = channelSnap[self[3]][self[2]] \cup {m}]
                                         ELSE /\ TRUE
                                              /\ UNCHANGED channelSnap
                              /\ UNCHANGED << sentSeq, phase, localSnap, 
                                              cutKnown, cut, markers >>

Starter(self) == /\ \A p \in Proc : phase[p] = "idle"
                 /\ phase' = [phase EXCEPT ![self[2]] = "recorded"]
                 /\ localSnap' = [localSnap EXCEPT ![self[2]] = app[self[2]]]
                 /\ markers' = (markers \cup OutgoingMarkers(self[2]))
                 /\ UNCHANGED << app, sentSeq, network, postRecord, cutKnown, 
                                 cut, channelSnap >>

CutDeliverer(self) == /\ \E z \in markers : z.src = self[2] /\ z.dst = self[3]
                      /\ \E z \in {x \in markers : x.src = self[2] /\ x.dst = self[3]}:
                           LET newlyRecorded == (phase[self[3]] = "idle") IN
                             LET prefix == {m \in postRecord[self[3]][self[2]] : m.seq <= z.limit} IN
                               /\ markers' = (         (markers \ {z}) \cup
                                              IF newlyRecorded THEN OutgoingMarkers(self[3]) ELSE {})
                               /\ IF newlyRecorded
                                     THEN /\ phase' = [phase EXCEPT ![self[3]] = "recorded"]
                                          /\ localSnap' = [localSnap EXCEPT ![self[3]] = app[self[3]]]
                                     ELSE /\ TRUE
                                          /\ UNCHANGED << phase, localSnap >>
                               /\ cutKnown' = [cutKnown EXCEPT ![self[3]][self[2]] = TRUE]
                               /\ cut' = [cut EXCEPT ![self[3]][self[2]] = z.limit]
                               /\ channelSnap' = [channelSnap EXCEPT ![self[3]][self[2]] = prefix]
                      /\ UNCHANGED << app, sentSeq, network, postRecord >>

Finisher(self) == /\     phase[self[2]] = "recorded"
                     /\ \A q \in Proc \ {self[2]} :
                          cutKnown[self[2]][q]
                          /\ \A m \in network :
                               ~(m.src = q
                                 /\ m.dst = self[2]
                                 /\ m.seq <= cut[self[2]][q])
                  /\ phase' = [phase EXCEPT ![self[2]] = "done"]
                  /\ UNCHANGED << app, sentSeq, network, localSnap, postRecord, 
                                  cutKnown, cut, channelSnap, markers >>

Next == (\E self \in {<<"send", d[1], d[2], v>> : d \in Directed, v \in Value}: Sender(self))
           \/ (\E self \in {<<"deliver", d[1], d[2], s>> :
                              d \in Directed, s \in 1..MaxSend}: ApplicationDeliverer(self))
           \/ (\E self \in {<<"start", r>> : r \in Proc}: Starter(self))
           \/ (\E self \in {<<"cut", d[1], d[2]>> : d \in Directed}: CutDeliverer(self))
           \/ (\E self \in {<<"finish", p>> : p \in Proc}: Finisher(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"deliver", d[1], d[2], s>> :
                          d \in Directed, s \in 1..MaxSend} : WF_vars(ApplicationDeliverer(self))
        /\ \A self \in {<<"cut", d[1], d[2]>> : d \in Directed} : WF_vars(CutDeliverer(self))
        /\ \A self \in {<<"finish", p>> : p \in Proc} : WF_vars(Finisher(self))

\* END TRANSLATION

\* The generated process actions are the semantic implementation. These
\* wrappers expose the benchmark's exact parameterized observable API.
Vars == vars

Send(p, q, v) ==
    /\ p \in Proc
    /\ q \in Proc \ {p}
    /\ v \in Value
    /\ Sender(<<"send", p, q, v>>)

Deliver(p, q, s) ==
    /\ p \in Proc
    /\ q \in Proc \ {p}
    /\ s \in 1..MaxSend
    /\ ApplicationDeliverer(<<"deliver", p, q, s>>)

StartSnapshot(r) ==
    r \in Proc /\ Starter(<<"start", r>>)

DeliverCut(p, q) ==
    /\ p \in Proc
    /\ q \in Proc \ {p}
    /\ CutDeliverer(<<"cut", p, q>>)

PrefixDrained(p, q) ==
    \A m \in network :
      ~(m.src = q /\ m.dst = p /\ m.seq <= cut[p][q])

FinishSnapshot(p) ==
    p \in Proc /\ Finisher(<<"finish", p>>)

DeliverySystem ==
    \E p, q \in Proc, s \in 1..MaxSend : Deliver(p, q, s)

MarkerSystem == \E p, q \in Proc : DeliverCut(p, q)
FinishSystem == \E p \in Proc : FinishSnapshot(p)

TypeOK ==
    /\ Proc # {}
    /\ Cardinality(Proc) >= 2
    /\ Value # {}
    /\ MaxSend \in Nat \ {0}
    /\ app \in [Proc -> Nat]
    /\ sentSeq \in [Proc -> [Proc -> 0..MaxSend]]
    /\ network \subseteq Message
    /\ \A m \in network :
         m.src # m.dst /\ m.seq <= sentSeq[m.src][m.dst]
    /\ phase \in [Proc -> Phase]
    /\ localSnap \in [Proc -> Nat]
    /\ postRecord \in [Proc -> [Proc -> SUBSET Message]]
    /\ cutKnown \in [Proc -> [Proc -> BOOLEAN]]
    /\ cut \in [Proc -> [Proc -> 0..MaxSend]]
    /\ channelSnap \in [Proc -> [Proc -> SUBSET Message]]
    /\ markers \subseteq Marker
    /\ \A p, q \in Proc :
         /\ \A m \in postRecord[p][q] : m.src = q /\ m.dst = p
         /\ \A m \in channelSnap[p][q] : m.src = q /\ m.dst = p
    /\ \A m \in markers : m.src # m.dst

ClassifiedExactly(p, q) ==
    channelSnap[p][q] =
      {m \in postRecord[p][q] : m.seq <= cut[p][q]}

Safety ==
    /\ \A p \in Proc :
         phase[p] # "idle" => localSnap[p] <= app[p]
    /\ \A p \in Proc :
         phase[p] = "done" =>
           \A q \in Proc \ {p} :
             /\ cutKnown[p][q]
             /\ ClassifiedExactly(p, q)

SnapshotStarted == \E p \in Proc : phase[p] # "idle"
AllDone == \A p \in Proc : phase[p] = "done"
Liveness == SnapshotStarted ~> AllDone

StateConstraint ==
    \A p \in Proc : app[p] <= (Cardinality(Proc) - 1) * MaxSend

=============================================================================
