------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, Sequences

CONSTANTS Producers, Consumers, Size, MaxSeq

Participants == Producers \cup Consumers
Indices == 0..(Size - 1)
Sequences == 0..(MaxSeq - 1)
Phases == {"idle", "buffered", "draining", "reading"}

BeginWriters == {<<"begin-write", w>> : w \in Producers}
BufferWriters == {<<"buffer-write", w>> : w \in Producers}
FlushWriters == {<<"flush-release", w>> : w \in Producers}
FinishWriters == {<<"finish-write", w>> : w \in Producers}
BeginReaders == {<<"begin-read", r>> : r \in Consumers}
EndReaders == {<<"end-read", r>> : r \in Consumers}

(*
--algorithm ReleaseAcquireSequenceRing {
variables slots = [i \in Indices |-> -1],
          slotReaders = [i \in Indices |-> {}],
          nextSeq = 0,
          claimed = [w \in Producers |-> -1],
          writeBuffer = [w \in Producers |-> <<>>],
          cursor = [r \in Consumers |-> -1],
          phase = [a \in Participants |-> "idle"],
          consumed = [r \in Consumers |-> <<>>],
          publishedSeq = {};

process (BeginWriter \in BeginWriters) {
BeginWriteStep:
  while (TRUE) {
    with (writer = self[2]) {
      await phase[writer] = "idle" /\
            writeBuffer[writer] = <<>> /\
            nextSeq < MaxSeq /\
            (CHOOSE m \in {cursor[r] : r \in Consumers} :
               \A r \in Consumers : m <= cursor[r])
              >= nextSeq - Size;
      claimed[writer] := nextSeq ||
      nextSeq := nextSeq + 1 ||
      phase[writer] := "buffered";
    };
  };
}

fair process (BufferWriter \in BufferWriters) {
BufferWriteStep:
  while (TRUE) {
    with (writer = self[2]) {
      await phase[writer] = "buffered" /\
            claimed[writer] \in Sequences /\
            writeBuffer[writer] = <<>>;
      writeBuffer[writer] :=
        Append(writeBuffer[writer], claimed[writer]) ||
      phase[writer] := "draining";
    };
  };
}

fair+ process (FlushWriter \in FlushWriters) {
FlushReleaseStep:
  while (TRUE) {
    with (writer = self[2],
          sequence = CHOOSE s \in Sequences :
            writeBuffer[self[2]] # <<>> /\
            s = Head(writeBuffer[self[2]])) {
      await writeBuffer[writer] # <<>> /\
            slotReaders[sequence % Size] = {};
      slots[sequence % Size] := sequence ||
      publishedSeq := publishedSeq \cup {sequence} ||
      writeBuffer[writer] := Tail(writeBuffer[writer]);
    };
  };
}

fair process (FinishWriter \in FinishWriters) {
FinishWriteStep:
  while (TRUE) {
    with (writer = self[2]) {
      await phase[writer] = "draining" /\
            writeBuffer[writer] = <<>>;
      phase[writer] := "idle";
    };
  };
}

fair process (BeginReader \in BeginReaders) {
BeginReadStep:
  while (TRUE) {
    with (reader = self[2],
          sequence = cursor[self[2]] + 1,
          index = (cursor[self[2]] + 1) % Size) {
      await phase[reader] = "idle" /\
            sequence < nextSeq /\
            sequence \in publishedSeq /\
            slots[index] = sequence;
      slotReaders[index] := slotReaders[index] \cup {reader} ||
      consumed[reader] := Append(consumed[reader], sequence) ||
      phase[reader] := "reading";
    };
  };
}

fair process (EndReader \in EndReaders) {
EndReadStep:
  while (TRUE) {
    with (reader = self[2],
          sequence = cursor[self[2]] + 1,
          index = (cursor[self[2]] + 1) % Size) {
      await phase[reader] = "reading" /\
            reader \in slotReaders[index];
      slotReaders[index] := slotReaders[index] \ {reader} ||
      cursor[reader] := sequence ||
      phase[reader] := "idle";
    };
  };
}
}
*)
\* BEGIN TRANSLATION (chksum(pcal) = "5f62d132" /\ chksum(tla) = "3b7b16ce")
VARIABLES slots, slotReaders, nextSeq, claimed, writeBuffer, cursor, phase, 
          consumed, publishedSeq

vars == << slots, slotReaders, nextSeq, claimed, writeBuffer, cursor, phase, 
           consumed, publishedSeq >>

ProcSet == (BeginWriters) \cup (BufferWriters) \cup (FlushWriters) \cup (FinishWriters) \cup (BeginReaders) \cup (EndReaders)

Init == (* Global variables *)
        /\ slots = [i \in Indices |-> -1]
        /\ slotReaders = [i \in Indices |-> {}]
        /\ nextSeq = 0
        /\ claimed = [w \in Producers |-> -1]
        /\ writeBuffer = [w \in Producers |-> <<>>]
        /\ cursor = [r \in Consumers |-> -1]
        /\ phase = [a \in Participants |-> "idle"]
        /\ consumed = [r \in Consumers |-> <<>>]
        /\ publishedSeq = {}

BeginWriter(self) == /\ LET writer == self[2] IN
                          /\ phase[writer] = "idle" /\
                             writeBuffer[writer] = <<>> /\
                             nextSeq < MaxSeq /\
                             (CHOOSE m \in {cursor[r] : r \in Consumers} :
                                \A r \in Consumers : m <= cursor[r])
                               >= nextSeq - Size
                          /\ /\ claimed' = [claimed EXCEPT ![writer] = nextSeq]
                             /\ nextSeq' = nextSeq + 1
                             /\ phase' = [phase EXCEPT ![writer] = "buffered"]
                     /\ UNCHANGED << slots, slotReaders, writeBuffer, cursor, 
                                     consumed, publishedSeq >>

BufferWriter(self) == /\ LET writer == self[2] IN
                           /\ phase[writer] = "buffered" /\
                              claimed[writer] \in Sequences /\
                              writeBuffer[writer] = <<>>
                           /\ /\ phase' = [phase EXCEPT ![writer] = "draining"]
                              /\ writeBuffer' = [writeBuffer EXCEPT ![writer] = Append(writeBuffer[writer], claimed[writer])]
                      /\ UNCHANGED << slots, slotReaders, nextSeq, claimed, 
                                      cursor, consumed, publishedSeq >>

FlushWriter(self) == /\ LET writer == self[2] IN
                          LET sequence ==          CHOOSE s \in Sequences :
                                          writeBuffer[self[2]] # <<>> /\
                                          s = Head(writeBuffer[self[2]]) IN
                            /\ writeBuffer[writer] # <<>> /\
                               slotReaders[sequence % Size] = {}
                            /\ /\ publishedSeq' = (publishedSeq \cup {sequence})
                               /\ slots' = [slots EXCEPT ![sequence % Size] = sequence]
                               /\ writeBuffer' = [writeBuffer EXCEPT ![writer] = Tail(writeBuffer[writer])]
                     /\ UNCHANGED << slotReaders, nextSeq, claimed, cursor, 
                                     phase, consumed >>

FinishWriter(self) == /\ LET writer == self[2] IN
                           /\ phase[writer] = "draining" /\
                              writeBuffer[writer] = <<>>
                           /\ phase' = [phase EXCEPT ![writer] = "idle"]
                      /\ UNCHANGED << slots, slotReaders, nextSeq, claimed, 
                                      writeBuffer, cursor, consumed, 
                                      publishedSeq >>

BeginReader(self) == /\ LET reader == self[2] IN
                          LET sequence == cursor[self[2]] + 1 IN
                            LET index == (cursor[self[2]] + 1) % Size IN
                              /\ phase[reader] = "idle" /\
                                 sequence < nextSeq /\
                                 sequence \in publishedSeq /\
                                 slots[index] = sequence
                              /\ /\ consumed' = [consumed EXCEPT ![reader] = Append(consumed[reader], sequence)]
                                 /\ phase' = [phase EXCEPT ![reader] = "reading"]
                                 /\ slotReaders' = [slotReaders EXCEPT ![index] = slotReaders[index] \cup {reader}]
                     /\ UNCHANGED << slots, nextSeq, claimed, writeBuffer, 
                                     cursor, publishedSeq >>

EndReader(self) == /\ LET reader == self[2] IN
                        LET sequence == cursor[self[2]] + 1 IN
                          LET index == (cursor[self[2]] + 1) % Size IN
                            /\ phase[reader] = "reading" /\
                               reader \in slotReaders[index]
                            /\ /\ cursor' = [cursor EXCEPT ![reader] = sequence]
                               /\ phase' = [phase EXCEPT ![reader] = "idle"]
                               /\ slotReaders' = [slotReaders EXCEPT ![index] = slotReaders[index] \ {reader}]
                   /\ UNCHANGED << slots, nextSeq, claimed, writeBuffer, 
                                   consumed, publishedSeq >>

Next == (\E self \in BeginWriters: BeginWriter(self))
           \/ (\E self \in BufferWriters: BufferWriter(self))
           \/ (\E self \in FlushWriters: FlushWriter(self))
           \/ (\E self \in FinishWriters: FinishWriter(self))
           \/ (\E self \in BeginReaders: BeginReader(self))
           \/ (\E self \in EndReaders: EndReader(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in BufferWriters : WF_vars(BufferWriter(self))
        /\ \A self \in FlushWriters : SF_vars(FlushWriter(self))
        /\ \A self \in FinishWriters : WF_vars(FinishWriter(self))
        /\ \A self \in BeginReaders : WF_vars(BeginReader(self))
        /\ \A self \in EndReaders : WF_vars(EndReader(self))

\* END TRANSLATION 

\* PlusCal translation is generated by the pinned evaluator before scoring.

IndexOf(sequence) == sequence % Size
MinCursor ==
  CHOOSE m \in {cursor[r] : r \in Consumers} :
    \A r \in Consumers : m <= cursor[r]

BeginWrite(writer) ==
  /\ writer \in Producers
  /\ BeginWriter(<<"begin-write", writer>>)
BufferWrite(writer) ==
  /\ writer \in Producers
  /\ BufferWriter(<<"buffer-write", writer>>)
FlushRelease(writer) ==
  /\ writer \in Producers
  /\ FlushWriter(<<"flush-release", writer>>)
FinishWrite(writer) ==
  /\ writer \in Producers
  /\ FinishWriter(<<"finish-write", writer>>)
BeginRead(reader) ==
  /\ reader \in Consumers
  /\ BeginReader(<<"begin-read", reader>>)
EndRead(reader) ==
  /\ reader \in Consumers
  /\ EndReader(<<"end-read", reader>>)

Assumptions ==
  /\ Producers # {}
  /\ Consumers # {}
  /\ Producers \cap Consumers = {}
  /\ Size \in Nat \ {0}
  /\ MaxSeq \in Nat \ {0}

TypeOK ==
  /\ Assumptions
  /\ slots \in [Indices -> -1..(MaxSeq - 1)]
  /\ slotReaders \in [Indices -> SUBSET Consumers]
  /\ nextSeq \in 0..MaxSeq
  /\ claimed \in [Producers -> -1..(MaxSeq - 1)]
  /\ writeBuffer \in [Producers -> Seq(Sequences)]
  /\ cursor \in [Consumers -> -1..(MaxSeq - 1)]
  /\ phase \in [Participants -> Phases]
  /\ consumed \in [Consumers -> UNION {
       [1..n -> Sequences] : n \in 0..MaxSeq
     }]
  /\ publishedSeq \subseteq Sequences

OrderedHistories ==
  \A r \in Consumers :
    /\ cursor[r] =
         IF phase[r] = "reading"
         THEN Len(consumed[r]) - 2
         ELSE Len(consumed[r]) - 1
    /\ \A j \in 1..Len(consumed[r]) : consumed[r][j] = j - 1

BufferCoherence ==
  \A w \in Producers :
    /\ Len(writeBuffer[w]) <= 1
    /\ (phase[w] = "buffered" => writeBuffer[w] = <<>>)
    /\ (writeBuffer[w] # <<>> => phase[w] = "draining")

Safety == TypeOK /\ OrderedHistories /\ BufferCoherence

PrefixPublished(sequence) == 0..sequence \subseteq publishedSeq
Liveness ==
  /\ \A w \in Producers :
       /\ (phase[w] # "idle") ~> (phase[w] = "idle")
       /\ (writeBuffer[w] # <<>>) ~> (writeBuffer[w] = <<>>)
  /\ \A r \in Consumers :
       (phase[r] = "reading") ~> (phase[r] = "idle")
  /\ \A r \in Consumers, sequence \in Sequences :
       PrefixPublished(sequence) ~> (Len(consumed[r]) >= sequence + 1)

StateConstraint == nextSeq <= MaxSeq

=============================================================================
