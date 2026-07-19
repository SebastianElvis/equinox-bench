------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, Sequences, TLC

CONSTANTS Node, Faulty, T, MaxRound, MaxBVEvents, MaxAuxEvents,
          MaxCorrectSends, Zero, One, None

Correct == Node \ Faulty
Bit == {Zero, One}
Round == 0..MaxRound
Stage == {"start", "broadcast", "auxiliary", "terminal"}
BitOrNone == Bit \cup {None}
RoundOrNone == Round \cup {None}
BVRecord == [sender : Correct, round : Round, bit : Bit]

SentRecord(p, r, v) ==
    [sender |-> p, round |-> r, bit |-> v]

Parity(r) == IF r % 2 = 0 THEN Zero ELSE One

(* --algorithm ParityAgreement {
variables
  input \in [Correct -> Bit],
  round = [p \in Correct |-> 0],
  estimate = input,
  stage = [p \in Correct |-> "start"],
  bvSent = {},
  bvSeen =
    [p \in Correct |->
      [r \in Round |-> [v \in Bit |-> {}]]],
  contestants =
    [p \in Correct |-> [r \in Round |-> {}]],
  firstDelivered =
    [p \in Correct |-> [r \in Round |-> None]],
  auxSent =
    [p \in Correct |-> [r \in Round |-> {}]],
  auxSeen =
    [p \in Correct |->
      [r \in Round |-> [s \in Node |-> {}]]],
  qualifier =
    [p \in Correct |-> [r \in Round |-> {}]],
  decision = [p \in Correct |-> None],
  decisionRound = [p \in Correct |-> None];

define {
  HasSent(p, r, v) == SentRecord(p, r, v) \in bvSent
  AuxUnion(p, r, senders) ==
      UNION {auxSeen[p][r][s] : s \in senders}
}

fair process (Starter \in
  {<<"start", p>> : p \in Correct}) {
PCStartBroadcast:
  await stage[self[2]] = "start"
        /\ ~HasSent(self[2], round[self[2]], estimate[self[2]]);
  bvSent := bvSent \cup
    {SentRecord(self[2], round[self[2]], estimate[self[2]])};
  bvSeen[self[2]][round[self[2]]][estimate[self[2]]] :=
    bvSeen[self[2]][round[self[2]]][estimate[self[2]]] \cup {self[2]};
  stage[self[2]] := "broadcast";
  goto PCStartBroadcast;
}

fair process (CorrectBVReceiver \in
  {<<"correct-bv", p, sender, r, v>> :
     p \in Correct, sender \in Correct, r \in Round, v \in Bit}) {
PCReceiveCorrectBV:
  await round[self[2]] = self[4]
        /\ stage[self[2]] \in {"broadcast", "auxiliary"}
        /\ HasSent(self[3], self[4], self[5])
        /\ self[3] \notin bvSeen[self[2]][self[4]][self[5]];
  bvSeen[self[2]][self[4]][self[5]] :=
    bvSeen[self[2]][self[4]][self[5]] \cup {self[3]};
  goto PCReceiveCorrectBV;
}

process (ByzantineBVSender \in
  {<<"byzantine-bv", faulty, p, r, v>> :
     faulty \in Faulty, p \in Correct, r \in Round, v \in Bit}) {
PCByzantineBV:
  await round[self[3]] = self[4]
        /\ stage[self[3]] \in {"broadcast", "auxiliary"}
        /\ self[2] \notin bvSeen[self[3]][self[4]][self[5]];
  bvSeen[self[3]][self[4]][self[5]] :=
    bvSeen[self[3]][self[4]][self[5]] \cup {self[2]};
  goto PCByzantineBV;
}

fair process (Rebroadcaster \in
  {<<"rebroadcast", p, v>> : p \in Correct, v \in Bit}) {
PCRebroadcast:
  await stage[self[2]] \in {"broadcast", "auxiliary"}
        /\ Cardinality(bvSeen[self[2]][round[self[2]]][self[3]]) >= T + 1
        /\ ~HasSent(self[2], round[self[2]], self[3]);
  bvSent := bvSent \cup {SentRecord(self[2], round[self[2]], self[3])};
  bvSeen[self[2]][round[self[2]]][self[3]] :=
    bvSeen[self[2]][round[self[2]]][self[3]] \cup {self[2]};
  goto PCRebroadcast;
}

fair process (Deliverer \in
  {<<"deliver", p, v>> : p \in Correct, v \in Bit}) {
PCDeliver:
  await stage[self[2]] \in {"broadcast", "auxiliary"}
        /\ Cardinality(bvSeen[self[2]][round[self[2]]][self[3]]) >=
             2 * T + 1
        /\ self[3] \notin contestants[self[2]][round[self[2]]];
  contestants[self[2]][round[self[2]]] :=
    contestants[self[2]][round[self[2]]] \cup {self[3]};
  if (firstDelivered[self[2]][round[self[2]]] = None) {
    firstDelivered[self[2]][round[self[2]]] := self[3];
  };
  goto PCDeliver;
}

fair process (AuxSender \in
  {<<"send-aux", p>> : p \in Correct}) {
PCSendAux:
  await stage[self[2]] = "broadcast"
        /\ contestants[self[2]][round[self[2]]] # {}
        /\ auxSent[self[2]][round[self[2]]] = {};
  auxSent[self[2]][round[self[2]]] :=
    contestants[self[2]][round[self[2]]];
  auxSeen[self[2]][round[self[2]]][self[2]] :=
    contestants[self[2]][round[self[2]]];
  stage[self[2]] := "auxiliary";
  goto PCSendAux;
}

fair process (CorrectAuxReceiver \in
  {<<"correct-aux", p, sender, r>> :
     p \in Correct, sender \in Correct, r \in Round}) {
PCReceiveCorrectAux:
  await round[self[2]] = self[4]
        /\ stage[self[2]] = "auxiliary"
        /\ auxSent[self[3]][self[4]] # {}
        /\ auxSeen[self[2]][self[4]][self[3]] = {};
  auxSeen[self[2]][self[4]][self[3]] := auxSent[self[3]][self[4]];
  goto PCReceiveCorrectAux;
}

process (ByzantineAuxSender \in
  {<<"byzantine-aux", faulty, p, r, values>> :
     faulty \in Faulty, p \in Correct, r \in Round,
     values \in SUBSET Bit \ {{}}}) {
PCByzantineAux:
  await round[self[3]] = self[4]
        /\ stage[self[3]] = "auxiliary"
        /\ auxSeen[self[3]][self[4]][self[2]] = {};
  auxSeen[self[3]][self[4]][self[2]] := self[5];
  goto PCByzantineAux;
}

fair process (RoundFinisher \in
  {<<"finish", p, senders>> :
     p \in Correct, senders \in SUBSET Node}) {
PCFinishRound:
  with (r = round[self[2]],
        q = AuxUnion(self[2], round[self[2]], self[3])) {
    await Cardinality(self[3]) = Cardinality(Node) - T
          /\ stage[self[2]] = "auxiliary"
          /\ \A s \in self[3] : auxSeen[self[2]][r][s] # {}
          /\ q # {}
          /\ q \subseteq contestants[self[2]][r];
    qualifier[self[2]][r] := q;
    if (Cardinality(q) = 1) {
      estimate[self[2]] := CHOOSE v \in q : TRUE;
    } else {
      estimate[self[2]] := Parity(r);
    };
    if (decision[self[2]] = None /\ q = {Parity(r)}) {
      decisionRound[self[2]] := r;
      decision[self[2]] := Parity(r);
    };
    if (r < MaxRound) {
      round[self[2]] := r + 1;
      stage[self[2]] := "start";
    } else {
      stage[self[2]] := "terminal";
    };
  };
  goto PCFinishRound;
}
} *)

\* BEGIN TRANSLATION
VARIABLES input, round, estimate, stage, bvSent, bvSeen, contestants, 
          firstDelivered, auxSent, auxSeen, qualifier, decision, 
          decisionRound, pc

(* define statement *)
HasSent(p, r, v) == SentRecord(p, r, v) \in bvSent
AuxUnion(p, r, senders) ==
    UNION {auxSeen[p][r][s] : s \in senders}


vars == << input, round, estimate, stage, bvSent, bvSeen, contestants, 
           firstDelivered, auxSent, auxSeen, qualifier, decision, 
           decisionRound, pc >>

ProcSet == ({<<"start", p>> : p \in Correct}) \cup ({<<"correct-bv", p, sender, r, v>> :
                                                       p \in Correct, sender \in Correct, r \in Round, v \in Bit}) \cup ({<<"byzantine-bv", faulty, p, r, v>> :
                                                                                                                            faulty \in Faulty, p \in Correct, r \in Round, v \in Bit}) \cup ({<<"rebroadcast", p, v>> : p \in Correct, v \in Bit}) \cup ({<<"deliver", p, v>> : p \in Correct, v \in Bit}) \cup ({<<"send-aux", p>> : p \in Correct}) \cup ({<<"correct-aux", p, sender, r>> :
                                                                                                                                                                                                                                                                                                                                                               p \in Correct, sender \in Correct, r \in Round}) \cup ({<<"byzantine-aux", faulty, p, r, values>> :
                                                                                                                                                                                                                                                                                                                                                                                                                         faulty \in Faulty, p \in Correct, r \in Round,
                                                                                                                                                                                                                                                                                                                                                                                                                         values \in SUBSET Bit \ {{}}}) \cup ({<<"finish", p, senders>> :
                                                                                                                                                                                                                                                                                                                                                                                                                                                                 p \in Correct, senders \in SUBSET Node})

Init == (* Global variables *)
        /\ input \in [Correct -> Bit]
        /\ round = [p \in Correct |-> 0]
        /\ estimate = input
        /\ stage = [p \in Correct |-> "start"]
        /\ bvSent = {}
        /\ bvSeen = [p \in Correct |->
                      [r \in Round |-> [v \in Bit |-> {}]]]
        /\ contestants = [p \in Correct |-> [r \in Round |-> {}]]
        /\ firstDelivered = [p \in Correct |-> [r \in Round |-> None]]
        /\ auxSent = [p \in Correct |-> [r \in Round |-> {}]]
        /\ auxSeen = [p \in Correct |->
                       [r \in Round |-> [s \in Node |-> {}]]]
        /\ qualifier = [p \in Correct |-> [r \in Round |-> {}]]
        /\ decision = [p \in Correct |-> None]
        /\ decisionRound = [p \in Correct |-> None]
        /\ pc = [self \in ProcSet |-> CASE self \in {<<"start", p>> : p \in Correct} -> "PCStartBroadcast"
                                        [] self \in {<<"correct-bv", p, sender, r, v>> :
                                                       p \in Correct, sender \in Correct, r \in Round, v \in Bit} -> "PCReceiveCorrectBV"
                                        [] self \in {<<"byzantine-bv", faulty, p, r, v>> :
                                                       faulty \in Faulty, p \in Correct, r \in Round, v \in Bit} -> "PCByzantineBV"
                                        [] self \in {<<"rebroadcast", p, v>> : p \in Correct, v \in Bit} -> "PCRebroadcast"
                                        [] self \in {<<"deliver", p, v>> : p \in Correct, v \in Bit} -> "PCDeliver"
                                        [] self \in {<<"send-aux", p>> : p \in Correct} -> "PCSendAux"
                                        [] self \in {<<"correct-aux", p, sender, r>> :
                                                       p \in Correct, sender \in Correct, r \in Round} -> "PCReceiveCorrectAux"
                                        [] self \in {<<"byzantine-aux", faulty, p, r, values>> :
                                                       faulty \in Faulty, p \in Correct, r \in Round,
                                                       values \in SUBSET Bit \ {{}}} -> "PCByzantineAux"
                                        [] self \in {<<"finish", p, senders>> :
                                                       p \in Correct, senders \in SUBSET Node} -> "PCFinishRound"]

PCStartBroadcast(self) == /\ pc[self] = "PCStartBroadcast"
                          /\ stage[self[2]] = "start"
                             /\ ~HasSent(self[2], round[self[2]], estimate[self[2]])
                          /\ bvSent' = (        bvSent \cup
                                        {SentRecord(self[2], round[self[2]], estimate[self[2]])})
                          /\ bvSeen' = [bvSeen EXCEPT ![self[2]][round[self[2]]][estimate[self[2]]] = bvSeen[self[2]][round[self[2]]][estimate[self[2]]] \cup {self[2]}]
                          /\ stage' = [stage EXCEPT ![self[2]] = "broadcast"]
                          /\ pc' = [pc EXCEPT ![self] = "PCStartBroadcast"]
                          /\ UNCHANGED << input, round, estimate, contestants, 
                                          firstDelivered, auxSent, auxSeen, 
                                          qualifier, decision, decisionRound >>

Starter(self) == PCStartBroadcast(self)

PCReceiveCorrectBV(self) == /\ pc[self] = "PCReceiveCorrectBV"
                            /\ round[self[2]] = self[4]
                               /\ stage[self[2]] \in {"broadcast", "auxiliary"}
                               /\ HasSent(self[3], self[4], self[5])
                               /\ self[3] \notin bvSeen[self[2]][self[4]][self[5]]
                            /\ bvSeen' = [bvSeen EXCEPT ![self[2]][self[4]][self[5]] = bvSeen[self[2]][self[4]][self[5]] \cup {self[3]}]
                            /\ pc' = [pc EXCEPT ![self] = "PCReceiveCorrectBV"]
                            /\ UNCHANGED << input, round, estimate, stage, 
                                            bvSent, contestants, 
                                            firstDelivered, auxSent, auxSeen, 
                                            qualifier, decision, decisionRound >>

CorrectBVReceiver(self) == PCReceiveCorrectBV(self)

PCByzantineBV(self) == /\ pc[self] = "PCByzantineBV"
                       /\ round[self[3]] = self[4]
                          /\ stage[self[3]] \in {"broadcast", "auxiliary"}
                          /\ self[2] \notin bvSeen[self[3]][self[4]][self[5]]
                       /\ bvSeen' = [bvSeen EXCEPT ![self[3]][self[4]][self[5]] = bvSeen[self[3]][self[4]][self[5]] \cup {self[2]}]
                       /\ pc' = [pc EXCEPT ![self] = "PCByzantineBV"]
                       /\ UNCHANGED << input, round, estimate, stage, bvSent, 
                                       contestants, firstDelivered, auxSent, 
                                       auxSeen, qualifier, decision, 
                                       decisionRound >>

ByzantineBVSender(self) == PCByzantineBV(self)

PCRebroadcast(self) == /\ pc[self] = "PCRebroadcast"
                       /\ stage[self[2]] \in {"broadcast", "auxiliary"}
                          /\ Cardinality(bvSeen[self[2]][round[self[2]]][self[3]]) >= T + 1
                          /\ ~HasSent(self[2], round[self[2]], self[3])
                       /\ bvSent' = (bvSent \cup {SentRecord(self[2], round[self[2]], self[3])})
                       /\ bvSeen' = [bvSeen EXCEPT ![self[2]][round[self[2]]][self[3]] = bvSeen[self[2]][round[self[2]]][self[3]] \cup {self[2]}]
                       /\ pc' = [pc EXCEPT ![self] = "PCRebroadcast"]
                       /\ UNCHANGED << input, round, estimate, stage, 
                                       contestants, firstDelivered, auxSent, 
                                       auxSeen, qualifier, decision, 
                                       decisionRound >>

Rebroadcaster(self) == PCRebroadcast(self)

PCDeliver(self) == /\ pc[self] = "PCDeliver"
                   /\ stage[self[2]] \in {"broadcast", "auxiliary"}
                      /\ Cardinality(bvSeen[self[2]][round[self[2]]][self[3]]) >=
                           2 * T + 1
                      /\ self[3] \notin contestants[self[2]][round[self[2]]]
                   /\ contestants' = [contestants EXCEPT ![self[2]][round[self[2]]] = contestants[self[2]][round[self[2]]] \cup {self[3]}]
                   /\ IF firstDelivered[self[2]][round[self[2]]] = None
                         THEN /\ firstDelivered' = [firstDelivered EXCEPT ![self[2]][round[self[2]]] = self[3]]
                         ELSE /\ TRUE
                              /\ UNCHANGED firstDelivered
                   /\ pc' = [pc EXCEPT ![self] = "PCDeliver"]
                   /\ UNCHANGED << input, round, estimate, stage, bvSent, 
                                   bvSeen, auxSent, auxSeen, qualifier, 
                                   decision, decisionRound >>

Deliverer(self) == PCDeliver(self)

PCSendAux(self) == /\ pc[self] = "PCSendAux"
                   /\ stage[self[2]] = "broadcast"
                      /\ contestants[self[2]][round[self[2]]] # {}
                      /\ auxSent[self[2]][round[self[2]]] = {}
                   /\ auxSent' = [auxSent EXCEPT ![self[2]][round[self[2]]] = contestants[self[2]][round[self[2]]]]
                   /\ auxSeen' = [auxSeen EXCEPT ![self[2]][round[self[2]]][self[2]] = contestants[self[2]][round[self[2]]]]
                   /\ stage' = [stage EXCEPT ![self[2]] = "auxiliary"]
                   /\ pc' = [pc EXCEPT ![self] = "PCSendAux"]
                   /\ UNCHANGED << input, round, estimate, bvSent, bvSeen, 
                                   contestants, firstDelivered, qualifier, 
                                   decision, decisionRound >>

AuxSender(self) == PCSendAux(self)

PCReceiveCorrectAux(self) == /\ pc[self] = "PCReceiveCorrectAux"
                             /\ round[self[2]] = self[4]
                                /\ stage[self[2]] = "auxiliary"
                                /\ auxSent[self[3]][self[4]] # {}
                                /\ auxSeen[self[2]][self[4]][self[3]] = {}
                             /\ auxSeen' = [auxSeen EXCEPT ![self[2]][self[4]][self[3]] = auxSent[self[3]][self[4]]]
                             /\ pc' = [pc EXCEPT ![self] = "PCReceiveCorrectAux"]
                             /\ UNCHANGED << input, round, estimate, stage, 
                                             bvSent, bvSeen, contestants, 
                                             firstDelivered, auxSent, 
                                             qualifier, decision, 
                                             decisionRound >>

CorrectAuxReceiver(self) == PCReceiveCorrectAux(self)

PCByzantineAux(self) == /\ pc[self] = "PCByzantineAux"
                        /\ round[self[3]] = self[4]
                           /\ stage[self[3]] = "auxiliary"
                           /\ auxSeen[self[3]][self[4]][self[2]] = {}
                        /\ auxSeen' = [auxSeen EXCEPT ![self[3]][self[4]][self[2]] = self[5]]
                        /\ pc' = [pc EXCEPT ![self] = "PCByzantineAux"]
                        /\ UNCHANGED << input, round, estimate, stage, bvSent, 
                                        bvSeen, contestants, firstDelivered, 
                                        auxSent, qualifier, decision, 
                                        decisionRound >>

ByzantineAuxSender(self) == PCByzantineAux(self)

PCFinishRound(self) == /\ pc[self] = "PCFinishRound"
                       /\ LET r == round[self[2]] IN
                            LET q == AuxUnion(self[2], round[self[2]], self[3]) IN
                              /\ Cardinality(self[3]) = Cardinality(Node) - T
                                 /\ stage[self[2]] = "auxiliary"
                                 /\ \A s \in self[3] : auxSeen[self[2]][r][s] # {}
                                 /\ q # {}
                                 /\ q \subseteq contestants[self[2]][r]
                              /\ qualifier' = [qualifier EXCEPT ![self[2]][r] = q]
                              /\ IF Cardinality(q) = 1
                                    THEN /\ estimate' = [estimate EXCEPT ![self[2]] = CHOOSE v \in q : TRUE]
                                    ELSE /\ estimate' = [estimate EXCEPT ![self[2]] = Parity(r)]
                              /\ IF decision[self[2]] = None /\ q = {Parity(r)}
                                    THEN /\ decisionRound' = [decisionRound EXCEPT ![self[2]] = r]
                                         /\ decision' = [decision EXCEPT ![self[2]] = Parity(r)]
                                    ELSE /\ TRUE
                                         /\ UNCHANGED << decision, 
                                                         decisionRound >>
                              /\ IF r < MaxRound
                                    THEN /\ round' = [round EXCEPT ![self[2]] = r + 1]
                                         /\ stage' = [stage EXCEPT ![self[2]] = "start"]
                                    ELSE /\ stage' = [stage EXCEPT ![self[2]] = "terminal"]
                                         /\ round' = round
                       /\ pc' = [pc EXCEPT ![self] = "PCFinishRound"]
                       /\ UNCHANGED << input, bvSent, bvSeen, contestants, 
                                       firstDelivered, auxSent, auxSeen >>

RoundFinisher(self) == PCFinishRound(self)

(* Allow infinite stuttering to prevent deadlock on termination. *)
Terminating == /\ \A self \in ProcSet: pc[self] = "Done"
               /\ UNCHANGED vars

Next == (\E self \in {<<"start", p>> : p \in Correct}: Starter(self))
           \/ (\E self \in {<<"correct-bv", p, sender, r, v>> :
                              p \in Correct, sender \in Correct, r \in Round, v \in Bit}: CorrectBVReceiver(self))
           \/ (\E self \in {<<"byzantine-bv", faulty, p, r, v>> :
                              faulty \in Faulty, p \in Correct, r \in Round, v \in Bit}: ByzantineBVSender(self))
           \/ (\E self \in {<<"rebroadcast", p, v>> : p \in Correct, v \in Bit}: Rebroadcaster(self))
           \/ (\E self \in {<<"deliver", p, v>> : p \in Correct, v \in Bit}: Deliverer(self))
           \/ (\E self \in {<<"send-aux", p>> : p \in Correct}: AuxSender(self))
           \/ (\E self \in {<<"correct-aux", p, sender, r>> :
                              p \in Correct, sender \in Correct, r \in Round}: CorrectAuxReceiver(self))
           \/ (\E self \in {<<"byzantine-aux", faulty, p, r, values>> :
                              faulty \in Faulty, p \in Correct, r \in Round,
                              values \in SUBSET Bit \ {{}}}: ByzantineAuxSender(self))
           \/ (\E self \in {<<"finish", p, senders>> :
                              p \in Correct, senders \in SUBSET Node}: RoundFinisher(self))
           \/ Terminating

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in {<<"start", p>> : p \in Correct} : WF_vars(Starter(self))
        /\ \A self \in {<<"correct-bv", p, sender, r, v>> :
                          p \in Correct, sender \in Correct, r \in Round, v \in Bit} : WF_vars(CorrectBVReceiver(self))
        /\ \A self \in {<<"rebroadcast", p, v>> : p \in Correct, v \in Bit} : WF_vars(Rebroadcaster(self))
        /\ \A self \in {<<"deliver", p, v>> : p \in Correct, v \in Bit} : WF_vars(Deliverer(self))
        /\ \A self \in {<<"send-aux", p>> : p \in Correct} : WF_vars(AuxSender(self))
        /\ \A self \in {<<"correct-aux", p, sender, r>> :
                          p \in Correct, sender \in Correct, r \in Round} : WF_vars(CorrectAuxReceiver(self))
        /\ \A self \in {<<"finish", p, senders>> :
                          p \in Correct, senders \in SUBSET Node} : WF_vars(RoundFinisher(self))

Termination == <>(\A self \in ProcSet: pc[self] = "Done")

\* END TRANSLATION

\* The observable API deliberately wraps the generated, tagged PlusCal
\* processes.  This keeps the task's action signatures independent of pc.
StartBroadcast(p) ==
    /\ p \in Correct
    /\ PCStartBroadcast(<<"start", p>>)
ReceiveCorrectBV(p, sender, r, v) ==
    /\ p \in Correct
    /\ sender \in Correct
    /\ r \in Round
    /\ v \in Bit
    /\ PCReceiveCorrectBV(<<"correct-bv", p, sender, r, v>>)
ByzantineBV(faulty, p, r, v) ==
    /\ faulty \in Faulty
    /\ p \in Correct
    /\ r \in Round
    /\ v \in Bit
    /\ PCByzantineBV(<<"byzantine-bv", faulty, p, r, v>>)
Rebroadcast(p, v) ==
    /\ p \in Correct
    /\ v \in Bit
    /\ PCRebroadcast(<<"rebroadcast", p, v>>)
Deliver(p, v) ==
    /\ p \in Correct
    /\ v \in Bit
    /\ PCDeliver(<<"deliver", p, v>>)
SendAux(p) ==
    /\ p \in Correct
    /\ PCSendAux(<<"send-aux", p>>)
ReceiveCorrectAux(p, sender, r) ==
    /\ p \in Correct
    /\ sender \in Correct
    /\ r \in Round
    /\ PCReceiveCorrectAux(<<"correct-aux", p, sender, r>>)
ByzantineAux(faulty, p, r, values) ==
    /\ faulty \in Faulty
    /\ p \in Correct
    /\ r \in Round
    /\ values \in SUBSET Bit \ {{}}
    /\ PCByzantineAux(<<"byzantine-aux", faulty, p, r, values>>)
FinishRound(p, senders) ==
    /\ p \in Correct
    /\ senders \in SUBSET Node
    /\ PCFinishRound(<<"finish", p, senders>>)

Assumptions ==
    /\ Node # {}
    /\ Faulty \subseteq Node
    /\ T \in Nat
    /\ Cardinality(Faulty) <= T
    /\ 3 * T < Cardinality(Node)
    /\ MaxRound \in Nat
    /\ MaxBVEvents \in Nat \ {0}
    /\ MaxAuxEvents \in Nat \ {0}
    /\ MaxCorrectSends \in Nat \ {0}
    /\ Cardinality({Zero, One, None}) = 3
    /\ None \notin Node

TypeOK ==
    /\ Assumptions
    /\ input \in [Correct -> Bit]
    /\ round \in [Correct -> Round]
    /\ estimate \in [Correct -> Bit]
    /\ stage \in [Correct -> Stage]
    /\ bvSent \subseteq BVRecord
    /\ bvSeen \in [Correct -> [Round -> [Bit -> SUBSET Node]]]
    /\ contestants \in [Correct -> [Round -> SUBSET Bit]]
    /\ firstDelivered \in [Correct -> [Round -> BitOrNone]]
    /\ auxSent \in [Correct -> [Round -> SUBSET Bit]]
    /\ auxSeen \in [Correct -> [Round -> [Node -> SUBSET Bit]]]
    /\ qualifier \in [Correct -> [Round -> SUBSET Bit]]
    /\ decision \in [Correct -> BitOrNone]
    /\ decisionRound \in [Correct -> RoundOrNone]

Agreement ==
    Cardinality({v \in Bit : \E p \in Correct : decision[p] = v}) <= 1

Validity ==
    \A v \in Bit :
      (\A p \in Correct : input[p] = v) =>
        \A p \in Correct : decision[p] \in {None, v}

BVJustification ==
    \A p \in Correct :
      \A r \in Round :
        \A v \in contestants[p][r] :
          \E sender \in Correct : HasSent(sender, r, v)

EvidenceWellFormed ==
    /\ \A p \in Correct, r \in Round, v \in Bit :
         bvSeen[p][r][v] \subseteq Node
    /\ \A p \in Correct, r \in Round :
         /\ qualifier[p][r] \subseteq contestants[p][r]
         /\ qualifier[p][r] # {} =>
              Cardinality(qualifier[p][r]) \in {1, 2}
    /\ \A p \in Correct :
         /\ (decision[p] = None) = (decisionRound[p] = None)
         /\ decision[p] # None =>
              /\ qualifier[p][decisionRound[p]] = {decision[p]}
              /\ decision[p] = Parity(decisionRound[p])

Safety ==
    TypeOK /\ Agreement /\ Validity /\ BVJustification /\ EvidenceWellFormed

GoodRound(r) ==
    \A p \in Correct : firstDelivered[p][r] = Parity(r)

UniformDelivery ==
    \A p, q \in Correct, r \in Round, v \in Bit :
      v \in contestants[p][r]
        ~> (v \in contestants[q][r]
              \/ round[q] > r
              \/ stage[q] = "terminal")

GoodRoundProgress ==
    \A r \in 0..(MaxRound - 2) :
      GoodRound(r) ~> (\A p \in Correct : decision[p] # None)

Liveness == UniformDelivery /\ GoodRoundProgress

StateConstraint ==
    /\ Cardinality(
         {e \in Correct \X Round \X Bit \X Node :
            e[4] \in bvSeen[e[1]][e[2]][e[3]]}) <= MaxBVEvents
    /\ Cardinality(
         {e \in Correct \X Round \X Node :
            auxSeen[e[1]][e[2]][e[3]] # {}}) <= MaxAuxEvents
    /\ Cardinality(bvSent) <= MaxCorrectSends

=============================================================================
