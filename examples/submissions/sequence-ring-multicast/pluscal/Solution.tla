------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, Sequences

CONSTANTS Producers, Consumers, Size, MaxSeq

Participants == Producers \cup Consumers
Indices == 0..(Size - 1)
Sequences == 0..(MaxSeq - 1)
Phases == {"advance", "access"}

BeginWriters == {<<"begin-write", w>> : w \in Producers}
EndWriters == {<<"end-write", w>> : w \in Producers}
BeginReaders == {<<"begin-read", r>> : r \in Consumers}
EndReaders == {<<"end-read", r>> : r \in Consumers}

IndexOf(sequence) == sequence % Size
RoundOf(sequence) == sequence \div Size
ExpectedParity(sequence) == RoundOf(sequence) % 2 = 0

(*
--algorithm SequenceRingMulticast {
variables slots = [i \in Indices |-> -1],
          slotReaders = [i \in Indices |-> {}],
          slotWriters = [i \in Indices |-> {}],
          nextSeq = 0,
          claimed = [w \in Producers |-> -1],
          publishedParity = [i \in Indices |-> FALSE],
          cursor = [r \in Consumers |-> -1],
          phase = [a \in Participants |-> "advance"],
          consumed = [r \in Consumers |-> <<>>],
          publishedSeq = {};

process (BeginWriter \in BeginWriters) {
BeginWriteStep:
  while (TRUE) {
    with (writer = self[2],
          sequence = nextSeq,
          index = nextSeq % Size) {
      await phase[writer] = "advance" /\
            nextSeq < MaxSeq /\
            (CHOOSE m \in {cursor[r] : r \in Consumers} :
               \A r \in Consumers : m <= cursor[r])
              >= sequence - Size /\
            slotReaders[index] = {} /\
            slotWriters[index] = {};
      slots[index] := sequence ||
      slotWriters[index] := slotWriters[index] \cup {writer} ||
      claimed[writer] := sequence ||
      nextSeq := nextSeq + 1 ||
      phase[writer] := "access";
    };
  };
}

process (EndWriter \in EndWriters) {
EndWriteStep:
  while (TRUE) {
    with (writer = self[2],
          sequence = claimed[self[2]],
          index = claimed[self[2]] % Size) {
      await phase[writer] = "access" /\
            claimed[writer] \in Sequences /\
            writer \in slotWriters[index];
      slotWriters[index] := slotWriters[index] \ {writer} ||
      publishedParity[index] := ~publishedParity[index] ||
      publishedSeq := publishedSeq \cup {sequence} ||
      phase[writer] := "advance";
    };
  };
}

fair process (BeginReader \in BeginReaders) {
BeginReadStep:
  while (TRUE) {
    with (reader = self[2],
          sequence = cursor[self[2]] + 1,
          index = (cursor[self[2]] + 1) % Size) {
      await phase[reader] = "advance" /\
            sequence < nextSeq /\
            sequence \in Sequences /\
            publishedParity[index] = ExpectedParity(sequence) /\
            slotWriters[index] = {};
      slotReaders[index] := slotReaders[index] \cup {reader} ||
      consumed[reader] := Append(consumed[reader], slots[index]) ||
      phase[reader] := "access";
    };
  };
}

fair process (EndReader \in EndReaders) {
EndReadStep:
  while (TRUE) {
    with (reader = self[2],
          sequence = cursor[self[2]] + 1,
          index = (cursor[self[2]] + 1) % Size) {
      await phase[reader] = "access" /\
            reader \in slotReaders[index];
      slotReaders[index] := slotReaders[index] \ {reader} ||
      cursor[reader] := sequence ||
      phase[reader] := "advance";
    };
  };
}
}
*)

\* BEGIN TRANSLATION
VARIABLES slots, slotReaders, slotWriters, nextSeq, claimed, publishedParity, 
          cursor, phase, consumed, publishedSeq

vars == << slots, slotReaders, slotWriters, nextSeq, claimed, publishedParity, 
           cursor, phase, consumed, publishedSeq >>

ProcSet == (BeginWriters) \cup (EndWriters) \cup (BeginReaders) \cup (EndReaders)

Init == (* Global variables *)
        /\ slots = [i \in Indices |-> -1]
        /\ slotReaders = [i \in Indices |-> {}]
        /\ slotWriters = [i \in Indices |-> {}]
        /\ nextSeq = 0
        /\ claimed = [w \in Producers |-> -1]
        /\ publishedParity = [i \in Indices |-> FALSE]
        /\ cursor = [r \in Consumers |-> -1]
        /\ phase = [a \in Participants |-> "advance"]
        /\ consumed = [r \in Consumers |-> <<>>]
        /\ publishedSeq = {}

BeginWriter(self) == /\ LET writer == self[2] IN
                          LET sequence == nextSeq IN
                            LET index == nextSeq % Size IN
                              /\ phase[writer] = "advance" /\
                                 nextSeq < MaxSeq /\
                                 (CHOOSE m \in {cursor[r] : r \in Consumers} :
                                    \A r \in Consumers : m <= cursor[r])
                                   >= sequence - Size /\
                                 slotReaders[index] = {} /\
                                 slotWriters[index] = {}
                              /\ /\ claimed' = [claimed EXCEPT ![writer] = sequence]
                                 /\ nextSeq' = nextSeq + 1
                                 /\ phase' = [phase EXCEPT ![writer] = "access"]
                                 /\ slotWriters' = [slotWriters EXCEPT ![index] = slotWriters[index] \cup {writer}]
                                 /\ slots' = [slots EXCEPT ![index] = sequence]
                     /\ UNCHANGED << slotReaders, publishedParity, cursor, 
                                     consumed, publishedSeq >>

EndWriter(self) == /\ LET writer == self[2] IN
                        LET sequence == claimed[self[2]] IN
                          LET index == claimed[self[2]] % Size IN
                            /\ phase[writer] = "access" /\
                               claimed[writer] \in Sequences /\
                               writer \in slotWriters[index]
                            /\ /\ phase' = [phase EXCEPT ![writer] = "advance"]
                               /\ publishedParity' = [publishedParity EXCEPT ![index] = ~publishedParity[index]]
                               /\ publishedSeq' = (publishedSeq \cup {sequence})
                               /\ slotWriters' = [slotWriters EXCEPT ![index] = slotWriters[index] \ {writer}]
                   /\ UNCHANGED << slots, slotReaders, nextSeq, claimed, 
                                   cursor, consumed >>

BeginReader(self) == /\ LET reader == self[2] IN
                          LET sequence == cursor[self[2]] + 1 IN
                            LET index == (cursor[self[2]] + 1) % Size IN
                              /\ phase[reader] = "advance" /\
                                 sequence < nextSeq /\
                                 sequence \in Sequences /\
                                 publishedParity[index] = ExpectedParity(sequence) /\
                                 slotWriters[index] = {}
                              /\ /\ consumed' = [consumed EXCEPT ![reader] = Append(consumed[reader], slots[index])]
                                 /\ phase' = [phase EXCEPT ![reader] = "access"]
                                 /\ slotReaders' = [slotReaders EXCEPT ![index] = slotReaders[index] \cup {reader}]
                     /\ UNCHANGED << slots, slotWriters, nextSeq, claimed, 
                                     publishedParity, cursor, publishedSeq >>

EndReader(self) == /\ LET reader == self[2] IN
                        LET sequence == cursor[self[2]] + 1 IN
                          LET index == (cursor[self[2]] + 1) % Size IN
                            /\ phase[reader] = "access" /\
                               reader \in slotReaders[index]
                            /\ /\ cursor' = [cursor EXCEPT ![reader] = sequence]
                               /\ phase' = [phase EXCEPT ![reader] = "advance"]
                               /\ slotReaders' = [slotReaders EXCEPT ![index] = slotReaders[index] \ {reader}]
                   /\ UNCHANGED << slots, slotWriters, nextSeq, claimed, 
                                   publishedParity, consumed, publishedSeq >>

Next == (\E self \in BeginWriters: BeginWriter(self))
           \/ (\E self \in EndWriters: EndWriter(self))
           \/ (\E self \in BeginReaders: BeginReader(self))
           \/ (\E self \in EndReaders: EndReader(self))

Spec == /\ Init /\ [][Next]_vars
        /\ \A self \in BeginReaders : WF_vars(BeginReader(self))
        /\ \A self \in EndReaders : WF_vars(EndReader(self))

\* END TRANSLATION

IsPublished(sequence) ==
    /\ sequence \in Sequences
    /\ publishedParity[IndexOf(sequence)] = ExpectedParity(sequence)

MinCursor ==
    CHOOSE m \in {cursor[r] : r \in Consumers} :
      \A r \in Consumers : m <= cursor[r]

BeginWrite(writer) ==
    /\ writer \in Producers
    /\ BeginWriter(<<"begin-write", writer>>)

EndWrite(writer) ==
    /\ writer \in Producers
    /\ EndWriter(<<"end-write", writer>>)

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
    /\ slotWriters \in [Indices -> SUBSET Producers]
    /\ nextSeq \in 0..MaxSeq
    /\ claimed \in [Producers -> -1..(MaxSeq - 1)]
    /\ publishedParity \in [Indices -> BOOLEAN]
    /\ cursor \in [Consumers -> -1..(MaxSeq - 1)]
    /\ phase \in [Participants -> Phases]
    /\ consumed \in [Consumers -> UNION {
         [1..n -> Sequences] : n \in 0..MaxSeq
       }]
    /\ publishedSeq \subseteq Sequences

NoDataRaces ==
    \A i \in Indices :
      /\ Cardinality(slotWriters[i]) <= 1
      /\ slotWriters[i] # {} => slotReaders[i] = {}

OrderedHistories ==
    \A r \in Consumers :
      /\ cursor[r] =
           IF phase[r] = "advance"
             THEN Len(consumed[r]) - 1
             ELSE Len(consumed[r]) - 2
      /\ \A j \in 1..Len(consumed[r]) :
           consumed[r][j] = j - 1

Safety == NoDataRaces /\ OrderedHistories

PrefixPublished(sequence) == 0..sequence \subseteq publishedSeq

Liveness ==
    \A r \in Consumers, sequence \in Sequences :
      PrefixPublished(sequence) ~> (Len(consumed[r]) >= sequence + 1)

StateConstraint == nextSeq <= MaxSeq

=============================================================================
