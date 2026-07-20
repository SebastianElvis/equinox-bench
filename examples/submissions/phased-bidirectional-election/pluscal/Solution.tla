------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets

CONSTANTS N, MaxPhase

Node == 0..(N - 1)
Direction == {"cw", "ccw"}
Status == {"active", "passive", "leader"}
Kind == {"probe", "reply"}

RECURSIVE Pow2(_)
Pow2(k) == IF k = 0 THEN 1 ELSE 2 * Pow2(k - 1)

NextNode(p, d) ==
    IF d = "cw" THEN (p + 1) % N ELSE (p + N - 1) % N

Opposite(d) == IF d = "cw" THEN "ccw" ELSE "cw"

MessageType ==
    [kind : Kind,
     origin : Node,
     round : 0..MaxPhase,
     dir : Direction,
     hops : 0..Pow2(MaxPhase),
     at : Node]

Launchers == {"launch"} \X Node
Suppressors == {"suppress"} \X Node
ProbeForwarders == {"forward-probe"} \X Node
ProbeTurners == {"turn-probe"} \X Node
ProbeReturners == {"return-probe"} \X Node
ReplyForwarders == {"forward-reply"} \X Node
ReplyAcceptors == {"accept-reply"} \X Node
ReplyDiscarders == {"discard-reply"} \X Node

(* --algorithm PhasedBidirectionalElection {
variables
  status = [p \in Node |-> "active"],
  phase = [p \in Node |-> 0],
  awaiting = [p \in Node |-> {}],
  messages = {};

fair process (Launcher \in Launchers) {
LaunchLoop:
  while (TRUE) {
    await status[self[2]] = "active" /\ awaiting[self[2]] = {};
    messages := messages \cup
      {[kind |-> "probe",
        origin |-> self[2],
        round |-> phase[self[2]],
        dir |-> "cw",
        hops |-> Pow2(phase[self[2]]) - 1,
        at |-> NextNode(self[2], "cw")],
       [kind |-> "probe",
        origin |-> self[2],
        round |-> phase[self[2]],
        dir |-> "ccw",
        hops |-> Pow2(phase[self[2]]) - 1,
        at |-> NextNode(self[2], "ccw")]} ||
    awaiting[self[2]] := Direction;
  };
}

fair process (Suppressor \in Suppressors) {
SuppressLoop:
  while (TRUE) {
    with (m \in messages) {
      await m.kind = "probe"
            /\ m.at = self[2]
            /\ m.origin # self[2]
            /\ status[self[2]] = "active"
            /\ self[2] > m.origin;
      messages := messages \ {m};
    };
  };
}

fair process (ProbeForwarder \in ProbeForwarders) {
ForwardProbeLoop:
  while (TRUE) {
    with (m \in messages) {
      await m.kind = "probe"
            /\ m.at = self[2]
            /\ m.origin # self[2]
            /\ ~(status[self[2]] = "active" /\ self[2] > m.origin)
            /\ m.hops > 0;
      if (m.origin > self[2] /\ status[self[2]] = "active") {
        messages := (messages \ {m}) \cup
          {[m EXCEPT
              !.at = NextNode(self[2], m.dir),
              !.hops = m.hops - 1]} ||
        status[self[2]] := "passive" ||
        awaiting[self[2]] := {};
      } else {
        messages := (messages \ {m}) \cup
          {[m EXCEPT
              !.at = NextNode(self[2], m.dir),
              !.hops = m.hops - 1]};
      };
    };
  };
}

fair process (ProbeTurner \in ProbeTurners) {
TurnProbeLoop:
  while (TRUE) {
    with (m \in messages) {
      await m.kind = "probe"
            /\ m.at = self[2]
            /\ m.origin # self[2]
            /\ ~(status[self[2]] = "active" /\ self[2] > m.origin)
            /\ m.hops = 0;
      if (m.origin > self[2] /\ status[self[2]] = "active") {
        messages := (messages \ {m}) \cup
          {[m EXCEPT
              !.kind = "reply",
              !.at = NextNode(self[2], Opposite(m.dir))]} ||
        status[self[2]] := "passive" ||
        awaiting[self[2]] := {};
      } else {
        messages := (messages \ {m}) \cup
          {[m EXCEPT
              !.kind = "reply",
              !.at = NextNode(self[2], Opposite(m.dir))]};
      };
    };
  };
}

fair process (ProbeReturner \in ProbeReturners) {
ReturnProbeLoop:
  while (TRUE) {
    with (m \in messages) {
      await m.kind = "probe"
            /\ m.at = self[2]
            /\ m.origin = self[2]
            /\ status[self[2]] = "active"
            /\ m.round = phase[self[2]];
      messages := messages \ {m} ||
      status[self[2]] := "leader" ||
      awaiting[self[2]] := {};
    };
  };
}

fair process (ReplyForwarder \in ReplyForwarders) {
ForwardReplyLoop:
  while (TRUE) {
    with (m \in messages) {
      await m.kind = "reply"
            /\ m.at = self[2]
            /\ m.origin # self[2];
      messages := (messages \ {m}) \cup
        {[m EXCEPT !.at = NextNode(self[2], Opposite(m.dir))]};
    };
  };
}

fair process (ReplyAcceptor \in ReplyAcceptors) {
AcceptReplyLoop:
  while (TRUE) {
    with (m \in messages) {
      await m.kind = "reply"
            /\ m.at = self[2]
            /\ m.origin = self[2]
            /\ status[self[2]] = "active"
            /\ m.round = phase[self[2]]
            /\ m.dir \in awaiting[self[2]]
            /\ (Cardinality(awaiting[self[2]]) > 1
                \/ phase[self[2]] < MaxPhase);
      if (awaiting[self[2]] \ {m.dir} = {}) {
        messages := messages \ {m} ||
        awaiting[self[2]] := awaiting[self[2]] \ {m.dir} ||
        phase[self[2]] := phase[self[2]] + 1;
      } else {
        messages := messages \ {m} ||
        awaiting[self[2]] := awaiting[self[2]] \ {m.dir};
      };
    };
  };
}

fair process (ReplyDiscarder \in ReplyDiscarders) {
DiscardReplyLoop:
  while (TRUE) {
    with (m \in messages) {
      await m.kind = "reply"
            /\ m.at = self[2]
            /\ m.origin = self[2]
            /\ (status[self[2]] # "active"
                \/ m.round # phase[self[2]]
                \/ m.dir \notin awaiting[self[2]]);
      messages := messages \ {m};
    };
  };
}
} *)
\* BEGIN TRANSLATION (chksum(pcal) = "fca22450" /\ chksum(tla) = "6b30b58a")
VARIABLES status, phase, awaiting, messages

vars == << status, phase, awaiting, messages >>

ProcSet == (Launchers) \cup (Suppressors) \cup (ProbeForwarders) \cup (ProbeTurners) \cup (ProbeReturners) \cup (ReplyForwarders) \cup (ReplyAcceptors) \cup (ReplyDiscarders)

Init == (* Global variables *)
        /\ status = [p \in Node |-> "active"]
        /\ phase = [p \in Node |-> 0]
        /\ awaiting = [p \in Node |-> {}]
        /\ messages = {}

Launcher(self) == /\ status[self[2]] = "active" /\ awaiting[self[2]] = {}
                  /\ /\ awaiting' = [awaiting EXCEPT ![self[2]] = Direction]
                     /\ messages' = (          messages \cup
                                     {[kind |-> "probe",
                                       origin |-> self[2],
                                       round |-> phase[self[2]],
                                       dir |-> "cw",
                                       hops |-> Pow2(phase[self[2]]) - 1,
                                       at |-> NextNode(self[2], "cw")],
                                      [kind |-> "probe",
                                       origin |-> self[2],
                                       round |-> phase[self[2]],
                                       dir |-> "ccw",
                                       hops |-> Pow2(phase[self[2]]) - 1,
                                       at |-> NextNode(self[2], "ccw")]})
                  /\ UNCHANGED << status, phase >>

Suppressor(self) == /\ \E m \in messages:
                         /\ m.kind = "probe"
                            /\ m.at = self[2]
                            /\ m.origin # self[2]
                            /\ status[self[2]] = "active"
                            /\ self[2] > m.origin
                         /\ messages' = messages \ {m}
                    /\ UNCHANGED << status, phase, awaiting >>

ProbeForwarder(self) == /\ \E m \in messages:
                             /\ m.kind = "probe"
                                /\ m.at = self[2]
                                /\ m.origin # self[2]
                                /\ ~(status[self[2]] = "active" /\ self[2] > m.origin)
                                /\ m.hops > 0
                             /\ IF m.origin > self[2] /\ status[self[2]] = "active"
                                   THEN /\ /\ awaiting' = [awaiting EXCEPT ![self[2]] = {}]
                                           /\ messages' = (          (messages \ {m}) \cup
                                                           {[m EXCEPT
                                                               !.at = NextNode(self[2], m.dir),
                                                               !.hops = m.hops - 1]})
                                           /\ status' = [status EXCEPT ![self[2]] = "passive"]
                                   ELSE /\ messages' = (          (messages \ {m}) \cup
                                                        {[m EXCEPT
                                                            !.at = NextNode(self[2], m.dir),
                                                            !.hops = m.hops - 1]})
                                        /\ UNCHANGED << status, awaiting >>
                        /\ phase' = phase

ProbeTurner(self) == /\ \E m \in messages:
                          /\ m.kind = "probe"
                             /\ m.at = self[2]
                             /\ m.origin # self[2]
                             /\ ~(status[self[2]] = "active" /\ self[2] > m.origin)
                             /\ m.hops = 0
                          /\ IF m.origin > self[2] /\ status[self[2]] = "active"
                                THEN /\ /\ awaiting' = [awaiting EXCEPT ![self[2]] = {}]
                                        /\ messages' = (          (messages \ {m}) \cup
                                                        {[m EXCEPT
                                                            !.kind = "reply",
                                                            !.at = NextNode(self[2], Opposite(m.dir))]})
                                        /\ status' = [status EXCEPT ![self[2]] = "passive"]
                                ELSE /\ messages' = (          (messages \ {m}) \cup
                                                     {[m EXCEPT
                                                         !.kind = "reply",
                                                         !.at = NextNode(self[2], Opposite(m.dir))]})
                                     /\ UNCHANGED << status, awaiting >>
                     /\ phase' = phase

ProbeReturner(self) == /\ \E m \in messages:
                            /\ m.kind = "probe"
                               /\ m.at = self[2]
                               /\ m.origin = self[2]
                               /\ status[self[2]] = "active"
                               /\ m.round = phase[self[2]]
                            /\ /\ awaiting' = [awaiting EXCEPT ![self[2]] = {}]
                               /\ messages' = messages \ {m}
                               /\ status' = [status EXCEPT ![self[2]] = "leader"]
                       /\ phase' = phase

ReplyForwarder(self) == /\ \E m \in messages:
                             /\ m.kind = "reply"
                                /\ m.at = self[2]
                                /\ m.origin # self[2]
                             /\ messages' = (          (messages \ {m}) \cup
                                             {[m EXCEPT !.at = NextNode(self[2], Opposite(m.dir))]})
                        /\ UNCHANGED << status, phase, awaiting >>

ReplyAcceptor(self) == /\ \E m \in messages:
                            /\ m.kind = "reply"
                               /\ m.at = self[2]
                               /\ m.origin = self[2]
                               /\ status[self[2]] = "active"
                               /\ m.round = phase[self[2]]
                               /\ m.dir \in awaiting[self[2]]
                               /\ (Cardinality(awaiting[self[2]]) > 1
                                   \/ phase[self[2]] < MaxPhase)
                            /\ IF awaiting[self[2]] \ {m.dir} = {}
                                  THEN /\ /\ awaiting' = [awaiting EXCEPT ![self[2]] = awaiting[self[2]] \ {m.dir}]
                                          /\ messages' = messages \ {m}
                                          /\ phase' = [phase EXCEPT ![self[2]] = phase[self[2]] + 1]
                                  ELSE /\ /\ awaiting' = [awaiting EXCEPT ![self[2]] = awaiting[self[2]] \ {m.dir}]
                                          /\ messages' = messages \ {m}
                                       /\ phase' = phase
                       /\ UNCHANGED status

ReplyDiscarder(self) == /\ \E m \in messages:
                             /\ m.kind = "reply"
                                /\ m.at = self[2]
                                /\ m.origin = self[2]
                                /\ (status[self[2]] # "active"
                                    \/ m.round # phase[self[2]]
                                    \/ m.dir \notin awaiting[self[2]])
                             /\ messages' = messages \ {m}
                        /\ UNCHANGED << status, phase, awaiting >>

Next == (\E self \in Launchers: Launcher(self))
           \/ (\E self \in Suppressors: Suppressor(self))
           \/ (\E self \in ProbeForwarders: ProbeForwarder(self))
           \/ (\E self \in ProbeTurners: ProbeTurner(self))
           \/ (\E self \in ProbeReturners: ProbeReturner(self))
           \/ (\E self \in ReplyForwarders: ReplyForwarder(self))
           \/ (\E self \in ReplyAcceptors: ReplyAcceptor(self))
           \/ (\E self \in ReplyDiscarders: ReplyDiscarder(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in Launchers : WF_vars(Launcher(self))
        /\ \A self \in Suppressors : WF_vars(Suppressor(self))
        /\ \A self \in ProbeForwarders : WF_vars(ProbeForwarder(self))
        /\ \A self \in ProbeTurners : WF_vars(ProbeTurner(self))
        /\ \A self \in ProbeReturners : WF_vars(ProbeReturner(self))
        /\ \A self \in ReplyForwarders : WF_vars(ReplyForwarder(self))
        /\ \A self \in ReplyAcceptors : WF_vars(ReplyAcceptor(self))
        /\ \A self \in ReplyDiscarders : WF_vars(ReplyDiscarder(self))

\* END TRANSLATION 

\* The translation block below is generated by the pinned PlusCal translator.

TypeOK ==
    /\ N \in Nat \ {0, 1}
    /\ MaxPhase \in Nat
    /\ status \in [Node -> Status]
    /\ phase \in [Node -> 0..MaxPhase]
    /\ awaiting \in [Node -> SUBSET Direction]
    /\ messages \subseteq MessageType

Launch(p) == p \in Node /\ Launcher(<<"launch", p>>)
SuppressProbe(p) == p \in Node /\ Suppressor(<<"suppress", p>>)
ForwardProbe(p) == p \in Node /\ ProbeForwarder(<<"forward-probe", p>>)
TurnProbe(p) == p \in Node /\ ProbeTurner(<<"turn-probe", p>>)
ReturnProbe(p) == p \in Node /\ ProbeReturner(<<"return-probe", p>>)
ForwardReply(p) == p \in Node /\ ReplyForwarder(<<"forward-reply", p>>)
AcceptReply(p) == p \in Node /\ ReplyAcceptor(<<"accept-reply", p>>)
DiscardReply(p) == p \in Node /\ ReplyDiscarder(<<"discard-reply", p>>)

LeaderSet == {p \in Node : status[p] = "leader"}
Highest == N - 1

WellFormedMessages ==
    \A m \in messages :
      /\ m.round <= MaxPhase
      /\ m.hops <= Pow2(m.round)
      /\ m.kind = "probe" \/ m.hops = 0

Safety ==
    /\ Cardinality(LeaderSet) <= 1
    /\ LeaderSet \subseteq {Highest}
    /\ \A p \in Node :
         status[p] # "active" => awaiting[p] = {}
    /\ WellFormedMessages

Liveness == <> (status[Highest] = "leader")

StateConstraint ==
    /\ Cardinality(messages) <= 2 * N
    /\ \A p \in Node : phase[p] <= MaxPhase

=============================================================================
