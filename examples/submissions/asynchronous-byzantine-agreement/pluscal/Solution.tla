------------------------- MODULE Solution -------------------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANTS Node, Faulty, Sender, T, MaxEchoReceipts, MaxReadyReceipts

Correct == Node \ Faulty
GuardEcho == (Cardinality(Node) + T + 2) \div 2
GuardReady == T + 1
GuardDecide == 2 * T + 1

(* --algorithm SingleCandidateBrachaTouegBroadcast {
variables
  started = FALSE,
  initSeen = {},
  sentEcho = {},
  sentReady = {},
  receivedEcho = [p \in Correct |-> {}],
  receivedReady = [p \in Correct |-> {}],
  decided = {};

fair process (EchoSender \in
  {<<"echo", p>> : p \in Correct}) {
PCSendEcho:
  await self[2] \notin sentEcho
        /\ (self[2] \in initSeen
            \/ Cardinality(receivedEcho[self[2]]) >= GuardEcho
            \/ Cardinality(receivedReady[self[2]]) >= GuardReady);
  sentEcho := sentEcho \cup {self[2]};
  goto PCSendEcho;
}

fair process (CorrectEchoReceiver \in
  {<<"receive-echo-correct", receiver, sender>> :
     receiver \in Correct, sender \in Correct}) {
PCReceiveCorrectEcho:
  await self[3] \in sentEcho
        /\ self[3] \notin receivedEcho[self[2]];
  receivedEcho[self[2]] :=
    receivedEcho[self[2]] \cup {self[3]};
  goto PCReceiveCorrectEcho;
}

process (FaultyEchoReceiver \in
  {<<"receive-echo-faulty", receiver, sender>> :
     receiver \in Correct, sender \in Faulty}) {
PCReceiveFaultyEcho:
  await self[3] \notin receivedEcho[self[2]];
  receivedEcho[self[2]] :=
    receivedEcho[self[2]] \cup {self[3]};
  goto PCReceiveFaultyEcho;
}

fair process (ReadySender \in
  {<<"ready", p>> : p \in Correct}) {
PCSendReady:
  await self[2] \in sentEcho
        /\ self[2] \notin sentReady
        /\ (Cardinality(receivedEcho[self[2]]) >= GuardEcho
            \/ Cardinality(receivedReady[self[2]]) >= GuardReady);
  sentReady := sentReady \cup {self[2]};
  goto PCSendReady;
}

fair process (CorrectReadyReceiver \in
  {<<"receive-ready-correct", receiver, sender>> :
     receiver \in Correct, sender \in Correct}) {
PCReceiveCorrectReady:
  await self[3] \in sentReady
        /\ self[3] \notin receivedReady[self[2]];
  receivedReady[self[2]] :=
    receivedReady[self[2]] \cup {self[3]};
  goto PCReceiveCorrectReady;
}

process (FaultyReadyReceiver \in
  {<<"receive-ready-faulty", receiver, sender>> :
     receiver \in Correct, sender \in Faulty}) {
PCReceiveFaultyReady:
  await self[3] \notin receivedReady[self[2]];
  receivedReady[self[2]] :=
    receivedReady[self[2]] \cup {self[3]};
  goto PCReceiveFaultyReady;
}

fair process (Decider \in
  {<<"decide", p>> : p \in Correct}) {
PCDecide:
  await self[2] \in sentReady
        /\ self[2] \notin decided
        /\ Cardinality(receivedReady[self[2]]) >= GuardDecide;
  decided := decided \cup {self[2]};
  goto PCDecide;
}

process (Transmitter \in
  {<<"broadcast", recipients>> : recipients \in SUBSET Correct}) {
PCBroadcast:
  await ~started
        /\ (Sender \in Correct => self[2] = Correct);
  started := TRUE;
  initSeen := self[2];
  goto PCBroadcast;
}
} *)

\* BEGIN TRANSLATION
VARIABLES started, initSeen, sentEcho, sentReady, receivedEcho, receivedReady, 
          decided, pc

vars == << started, initSeen, sentEcho, sentReady, receivedEcho, 
           receivedReady, decided, pc >>

ProcSet == ({<<"echo", p>> : p \in Correct}) \cup ({<<"receive-echo-correct", receiver, sender>> :
                                                      receiver \in Correct, sender \in Correct}) \cup ({<<"receive-echo-faulty", receiver, sender>> :
                                                                                                          receiver \in Correct, sender \in Faulty}) \cup ({<<"ready", p>> : p \in Correct}) \cup ({<<"receive-ready-correct", receiver, sender>> :
                                                                                                                                                                                                     receiver \in Correct, sender \in Correct}) \cup ({<<"receive-ready-faulty", receiver, sender>> :
                                                                                                                                                                                                                                                         receiver \in Correct, sender \in Faulty}) \cup ({<<"decide", p>> : p \in Correct}) \cup ({<<"broadcast", recipients>> : recipients \in SUBSET Correct})

Init == (* Global variables *)
        /\ started = FALSE
        /\ initSeen = {}
        /\ sentEcho = {}
        /\ sentReady = {}
        /\ receivedEcho = [p \in Correct |-> {}]
        /\ receivedReady = [p \in Correct |-> {}]
        /\ decided = {}
        /\ pc = [self \in ProcSet |-> CASE self \in {<<"echo", p>> : p \in Correct} -> "PCSendEcho"
                                        [] self \in {<<"receive-echo-correct", receiver, sender>> :
                                                       receiver \in Correct, sender \in Correct} -> "PCReceiveCorrectEcho"
                                        [] self \in {<<"receive-echo-faulty", receiver, sender>> :
                                                       receiver \in Correct, sender \in Faulty} -> "PCReceiveFaultyEcho"
                                        [] self \in {<<"ready", p>> : p \in Correct} -> "PCSendReady"
                                        [] self \in {<<"receive-ready-correct", receiver, sender>> :
                                                       receiver \in Correct, sender \in Correct} -> "PCReceiveCorrectReady"
                                        [] self \in {<<"receive-ready-faulty", receiver, sender>> :
                                                       receiver \in Correct, sender \in Faulty} -> "PCReceiveFaultyReady"
                                        [] self \in {<<"decide", p>> : p \in Correct} -> "PCDecide"
                                        [] self \in {<<"broadcast", recipients>> : recipients \in SUBSET Correct} -> "PCBroadcast"]

PCSendEcho(self) == /\ pc[self] = "PCSendEcho"
                    /\ self[2] \notin sentEcho
                       /\ (self[2] \in initSeen
                           \/ Cardinality(receivedEcho[self[2]]) >= GuardEcho
                           \/ Cardinality(receivedReady[self[2]]) >= GuardReady)
                    /\ sentEcho' = (sentEcho \cup {self[2]})
                    /\ pc' = [pc EXCEPT ![self] = "PCSendEcho"]
                    /\ UNCHANGED << started, initSeen, sentReady, receivedEcho, 
                                    receivedReady, decided >>

EchoSender(self) == PCSendEcho(self)

PCReceiveCorrectEcho(self) == /\ pc[self] = "PCReceiveCorrectEcho"
                              /\ self[3] \in sentEcho
                                 /\ self[3] \notin receivedEcho[self[2]]
                              /\ receivedEcho' = [receivedEcho EXCEPT ![self[2]] = receivedEcho[self[2]] \cup {self[3]}]
                              /\ pc' = [pc EXCEPT ![self] = "PCReceiveCorrectEcho"]
                              /\ UNCHANGED << started, initSeen, sentEcho, 
                                              sentReady, receivedReady, 
                                              decided >>

CorrectEchoReceiver(self) == PCReceiveCorrectEcho(self)

PCReceiveFaultyEcho(self) == /\ pc[self] = "PCReceiveFaultyEcho"
                             /\ self[3] \notin receivedEcho[self[2]]
                             /\ receivedEcho' = [receivedEcho EXCEPT ![self[2]] = receivedEcho[self[2]] \cup {self[3]}]
                             /\ pc' = [pc EXCEPT ![self] = "PCReceiveFaultyEcho"]
                             /\ UNCHANGED << started, initSeen, sentEcho, 
                                             sentReady, receivedReady, decided >>

FaultyEchoReceiver(self) == PCReceiveFaultyEcho(self)

PCSendReady(self) == /\ pc[self] = "PCSendReady"
                     /\ self[2] \in sentEcho
                        /\ self[2] \notin sentReady
                        /\ (Cardinality(receivedEcho[self[2]]) >= GuardEcho
                            \/ Cardinality(receivedReady[self[2]]) >= GuardReady)
                     /\ sentReady' = (sentReady \cup {self[2]})
                     /\ pc' = [pc EXCEPT ![self] = "PCSendReady"]
                     /\ UNCHANGED << started, initSeen, sentEcho, receivedEcho, 
                                     receivedReady, decided >>

ReadySender(self) == PCSendReady(self)

PCReceiveCorrectReady(self) == /\ pc[self] = "PCReceiveCorrectReady"
                               /\ self[3] \in sentReady
                                  /\ self[3] \notin receivedReady[self[2]]
                               /\ receivedReady' = [receivedReady EXCEPT ![self[2]] = receivedReady[self[2]] \cup {self[3]}]
                               /\ pc' = [pc EXCEPT ![self] = "PCReceiveCorrectReady"]
                               /\ UNCHANGED << started, initSeen, sentEcho, 
                                               sentReady, receivedEcho, 
                                               decided >>

CorrectReadyReceiver(self) == PCReceiveCorrectReady(self)

PCReceiveFaultyReady(self) == /\ pc[self] = "PCReceiveFaultyReady"
                              /\ self[3] \notin receivedReady[self[2]]
                              /\ receivedReady' = [receivedReady EXCEPT ![self[2]] = receivedReady[self[2]] \cup {self[3]}]
                              /\ pc' = [pc EXCEPT ![self] = "PCReceiveFaultyReady"]
                              /\ UNCHANGED << started, initSeen, sentEcho, 
                                              sentReady, receivedEcho, decided >>

FaultyReadyReceiver(self) == PCReceiveFaultyReady(self)

PCDecide(self) == /\ pc[self] = "PCDecide"
                  /\ self[2] \in sentReady
                     /\ self[2] \notin decided
                     /\ Cardinality(receivedReady[self[2]]) >= GuardDecide
                  /\ decided' = (decided \cup {self[2]})
                  /\ pc' = [pc EXCEPT ![self] = "PCDecide"]
                  /\ UNCHANGED << started, initSeen, sentEcho, sentReady, 
                                  receivedEcho, receivedReady >>

Decider(self) == PCDecide(self)

PCBroadcast(self) == /\ pc[self] = "PCBroadcast"
                     /\ ~started
                        /\ (Sender \in Correct => self[2] = Correct)
                     /\ started' = TRUE
                     /\ initSeen' = self[2]
                     /\ pc' = [pc EXCEPT ![self] = "PCBroadcast"]
                     /\ UNCHANGED << sentEcho, sentReady, receivedEcho, 
                                     receivedReady, decided >>

Transmitter(self) == PCBroadcast(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == (\E self \in {<<"echo", p>> : p \in Correct}: EchoSender(self))
           \/ (\E self \in {<<"receive-echo-correct", receiver, sender>> :
                              receiver \in Correct, sender \in Correct}: CorrectEchoReceiver(self))
           \/ (\E self \in {<<"receive-echo-faulty", receiver, sender>> :
                              receiver \in Correct, sender \in Faulty}: FaultyEchoReceiver(self))
           \/ (\E self \in {<<"ready", p>> : p \in Correct}: ReadySender(self))
           \/ (\E self \in {<<"receive-ready-correct", receiver, sender>> :
                              receiver \in Correct, sender \in Correct}: CorrectReadyReceiver(self))
           \/ (\E self \in {<<"receive-ready-faulty", receiver, sender>> :
                              receiver \in Correct, sender \in Faulty}: FaultyReadyReceiver(self))
           \/ (\E self \in {<<"decide", p>> : p \in Correct}: Decider(self))
           \/ (\E self \in {<<"broadcast", recipients>> : recipients \in SUBSET Correct}: Transmitter(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"echo", p>> : p \in Correct} : WF_vars(EchoSender(self))
        /\ \A self \in {<<"receive-echo-correct", receiver, sender>> :
                          receiver \in Correct, sender \in Correct} : WF_vars(CorrectEchoReceiver(self))
        /\ \A self \in {<<"ready", p>> : p \in Correct} : WF_vars(ReadySender(self))
        /\ \A self \in {<<"receive-ready-correct", receiver, sender>> :
                          receiver \in Correct, sender \in Correct} : WF_vars(CorrectReadyReceiver(self))
        /\ \A self \in {<<"decide", p>> : p \in Correct} : WF_vars(Decider(self))

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION

Broadcast(recipients) ==
  /\ recipients \subseteq Correct
  /\ PCBroadcast(<<"broadcast", recipients>>)
SendEcho(p) ==
  /\ p \in Correct
  /\ PCSendEcho(<<"echo", p>>)
ReceiveEcho(receiver, sender) ==
  /\ receiver \in Correct
  /\ sender \in Node
  /\ IF sender \in Correct
     THEN PCReceiveCorrectEcho(<<"receive-echo-correct", receiver, sender>>)
     ELSE PCReceiveFaultyEcho(<<"receive-echo-faulty", receiver, sender>>)
SendReady(p) ==
  /\ p \in Correct
  /\ PCSendReady(<<"ready", p>>)
ReceiveReady(receiver, sender) ==
  /\ receiver \in Correct
  /\ sender \in Node
  /\ IF sender \in Correct
     THEN PCReceiveCorrectReady(<<"receive-ready-correct", receiver, sender>>)
     ELSE PCReceiveFaultyReady(<<"receive-ready-faulty", receiver, sender>>)
Decide(p) ==
  /\ p \in Correct
  /\ PCDecide(<<"decide", p>>)

TypeOK ==
  /\ started \in BOOLEAN
  /\ initSeen \subseteq Correct
  /\ sentEcho \subseteq Correct
  /\ sentReady \subseteq Correct
  /\ receivedEcho \in [Correct -> SUBSET Node]
  /\ receivedReady \in [Correct -> SUBSET Node]
  /\ decided \subseteq Correct
  /\ pc \in [ProcSet -> STRING]

AuthenticatedReceipts ==
  /\ \A p \in Correct : receivedEcho[p] \subseteq sentEcho \cup Faulty
  /\ \A p \in Correct : receivedReady[p] \subseteq sentReady \cup Faulty

EchoEvidence ==
  \A p \in sentEcho :
    \/ p \in initSeen
    \/ Cardinality(receivedEcho[p]) >= GuardEcho
    \/ Cardinality(receivedReady[p]) >= GuardReady

ReadyEvidence ==
  \A p \in sentReady :
    /\ p \in sentEcho
    /\ \/ Cardinality(receivedEcho[p]) >= GuardEcho
       \/ Cardinality(receivedReady[p]) >= GuardReady

DecisionEvidence ==
  \A p \in decided :
    /\ p \in sentReady
    /\ Cardinality(receivedReady[p]) >= GuardDecide

CorrectBroadcastUniform ==
  Sender \in Correct /\ started => initSeen = Correct

Unforgeability == initSeen = {} => decided = {}

Safety ==
  /\ TypeOK
  /\ AuthenticatedReceipts
  /\ EchoEvidence
  /\ ReadyEvidence
  /\ DecisionEvidence
  /\ CorrectBroadcastUniform
  /\ Unforgeability

CorrectSenderValidity ==
  (started /\ Sender \in Correct) ~> (Correct \subseteq decided)

Relay ==
  \A p \in Correct : (p \in decided) ~> (Correct \subseteq decided)

Liveness == CorrectSenderValidity /\ Relay

StateConstraint ==
  /\ Cardinality(
       {<<p, q>> \in Correct \X Node : q \in receivedEcho[p]})
       <= MaxEchoReceipts
  /\ Cardinality(
       {<<p, q>> \in Correct \X Node : q \in receivedReady[p]})
       <= MaxReadyReceipts

=============================================================================
