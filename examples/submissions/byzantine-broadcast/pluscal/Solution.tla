------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, TLC

CONSTANTS Node, Faulty, Sender, T

Correct == Node \ Faulty
N == Cardinality(Node)

(* --algorithm ByzantineBroadcast {
variables
  started = FALSE,
  initSeen = {},
  sentEcho = {},
  received = [p \in Node |-> {}],
  delivered = {};

fair process (EchoSender \in
  {<<"send", p>> : p \in Correct}) {
PCSendEcho:
  await self[2] \notin sentEcho
        /\ (self[2] \in initSeen
            \/ Cardinality(received[self[2]]) >= N - 2 * T);
  sentEcho := sentEcho \cup {self[2]};
  goto PCSendEcho;
}

fair process (CorrectEchoReceiver \in
  {<<"receive-correct", receiver, sender>> :
     receiver \in Correct, sender \in Correct}) {
PCReceiveCorrectEcho:
  await self[3] \in sentEcho
        /\ self[3] \notin received[self[2]];
  received[self[2]] := received[self[2]] \cup {self[3]};
  goto PCReceiveCorrectEcho;
}

process (FaultyEchoReceiver \in
  {<<"receive-faulty", receiver, sender>> :
     receiver \in Correct, sender \in Faulty}) {
PCReceiveFaultyEcho:
  await self[3] \notin received[self[2]];
  received[self[2]] := received[self[2]] \cup {self[3]};
  goto PCReceiveFaultyEcho;
}

fair process (LocalDeliverer \in
  {<<"deliver", p>> : p \in Correct}) {
PCDeliver:
  await self[2] \notin delivered
        /\ Cardinality(received[self[2]]) >= N - T;
  delivered := delivered \cup {self[2]};
  goto PCDeliver;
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
VARIABLES started, initSeen, sentEcho, received, delivered, pc

vars == << started, initSeen, sentEcho, received, delivered, pc >>

ProcSet == ({<<"send", p>> : p \in Correct}) \cup ({<<"receive-correct", receiver, sender>> :
                                                      receiver \in Correct, sender \in Correct}) \cup ({<<"receive-faulty", receiver, sender>> :
                                                                                                          receiver \in Correct, sender \in Faulty}) \cup ({<<"deliver", p>> : p \in Correct}) \cup ({<<"broadcast", recipients>> : recipients \in SUBSET Correct})

Init == (* Global variables *)
        /\ started = FALSE
        /\ initSeen = {}
        /\ sentEcho = {}
        /\ received = [p \in Node |-> {}]
        /\ delivered = {}
        /\ pc = [self \in ProcSet |-> CASE self \in {<<"send", p>> : p \in Correct} -> "PCSendEcho"
                                        [] self \in {<<"receive-correct", receiver, sender>> :
                                                       receiver \in Correct, sender \in Correct} -> "PCReceiveCorrectEcho"
                                        [] self \in {<<"receive-faulty", receiver, sender>> :
                                                       receiver \in Correct, sender \in Faulty} -> "PCReceiveFaultyEcho"
                                        [] self \in {<<"deliver", p>> : p \in Correct} -> "PCDeliver"
                                        [] self \in {<<"broadcast", recipients>> : recipients \in SUBSET Correct} -> "PCBroadcast"]

PCSendEcho(self) == /\ pc[self] = "PCSendEcho"
                    /\ self[2] \notin sentEcho
                       /\ (self[2] \in initSeen
                           \/ Cardinality(received[self[2]]) >= N - 2 * T)
                    /\ sentEcho' = (sentEcho \cup {self[2]})
                    /\ pc' = [pc EXCEPT ![self] = "PCSendEcho"]
                    /\ UNCHANGED << started, initSeen, received, delivered >>

EchoSender(self) == PCSendEcho(self)

PCReceiveCorrectEcho(self) == /\ pc[self] = "PCReceiveCorrectEcho"
                              /\ self[3] \in sentEcho
                                 /\ self[3] \notin received[self[2]]
                              /\ received' = [received EXCEPT ![self[2]] = received[self[2]] \cup {self[3]}]
                              /\ pc' = [pc EXCEPT ![self] = "PCReceiveCorrectEcho"]
                              /\ UNCHANGED << started, initSeen, sentEcho, 
                                              delivered >>

CorrectEchoReceiver(self) == PCReceiveCorrectEcho(self)

PCReceiveFaultyEcho(self) == /\ pc[self] = "PCReceiveFaultyEcho"
                             /\ self[3] \notin received[self[2]]
                             /\ received' = [received EXCEPT ![self[2]] = received[self[2]] \cup {self[3]}]
                             /\ pc' = [pc EXCEPT ![self] = "PCReceiveFaultyEcho"]
                             /\ UNCHANGED << started, initSeen, sentEcho, 
                                             delivered >>

FaultyEchoReceiver(self) == PCReceiveFaultyEcho(self)

PCDeliver(self) == /\ pc[self] = "PCDeliver"
                   /\ self[2] \notin delivered
                      /\ Cardinality(received[self[2]]) >= N - T
                   /\ delivered' = (delivered \cup {self[2]})
                   /\ pc' = [pc EXCEPT ![self] = "PCDeliver"]
                   /\ UNCHANGED << started, initSeen, sentEcho, received >>

LocalDeliverer(self) == PCDeliver(self)

PCBroadcast(self) == /\ pc[self] = "PCBroadcast"
                     /\ ~started
                        /\ (Sender \in Correct => self[2] = Correct)
                     /\ started' = TRUE
                     /\ initSeen' = self[2]
                     /\ pc' = [pc EXCEPT ![self] = "PCBroadcast"]
                     /\ UNCHANGED << sentEcho, received, delivered >>

Transmitter(self) == PCBroadcast(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == (\E self \in {<<"send", p>> : p \in Correct}: EchoSender(self))
           \/ (\E self \in {<<"receive-correct", receiver, sender>> :
                              receiver \in Correct, sender \in Correct}: CorrectEchoReceiver(self))
           \/ (\E self \in {<<"receive-faulty", receiver, sender>> :
                              receiver \in Correct, sender \in Faulty}: FaultyEchoReceiver(self))
           \/ (\E self \in {<<"deliver", p>> : p \in Correct}: LocalDeliverer(self))
           \/ (\E self \in {<<"broadcast", recipients>> : recipients \in SUBSET Correct}: Transmitter(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"send", p>> : p \in Correct} : WF_vars(EchoSender(self))
        /\ \A self \in {<<"receive-correct", receiver, sender>> :
                          receiver \in Correct, sender \in Correct} : WF_vars(CorrectEchoReceiver(self))
        /\ \A self \in {<<"deliver", p>> : p \in Correct} : WF_vars(LocalDeliverer(self))

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION

Broadcast(recipients) ==
    /\ recipients \in SUBSET Correct
    /\ PCBroadcast(<<"broadcast", recipients>>)

SendEcho(p) ==
    /\ p \in Correct
    /\ PCSendEcho(<<"send", p>>)

ReceiveEcho(receiver, sender) ==
    /\ receiver \in Correct
    /\ sender \in Node
    /\ IF sender \in Correct
          THEN PCReceiveCorrectEcho(
                 <<"receive-correct", receiver, sender>>)
          ELSE PCReceiveFaultyEcho(
                 <<"receive-faulty", receiver, sender>>)

Deliver(p) ==
    /\ p \in Correct
    /\ PCDeliver(<<"deliver", p>>)

Assumptions ==
    /\ Node # {}
    /\ Faulty \subseteq Node
    /\ Sender \in Node
    /\ T \in Nat
    /\ Cardinality(Faulty) <= T
    /\ 3 * T < N

TypeOK ==
    /\ Assumptions
    /\ started \in BOOLEAN
    /\ initSeen \subseteq Correct
    /\ sentEcho \subseteq Correct
    /\ received \in [Node -> SUBSET Node]
    /\ delivered \subseteq Correct

Safety ==
    /\ initSeen \subseteq Correct
    /\ sentEcho \subseteq Correct
    /\ delivered \subseteq Correct

Validity ==
    (started /\ Sender \in Correct) ~> (Correct \subseteq delivered)

Relay ==
    \A p \in Correct :
      (p \in delivered) ~> (Correct \subseteq delivered)

Liveness == Validity /\ Relay

StateConstraint == TRUE

=============================================================================
