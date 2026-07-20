------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, Sequences

CONSTANTS Producers, Consumers, Size, MaxSeq

Participants == Producers \cup Consumers
Indices == 0..(Size - 1)
Sequences == 0..(MaxSeq - 1)
Phases == {"idle", "buffered", "draining", "reading"}

VARIABLES slots, slotReaders, nextSeq, claimed, writeBuffer,
          cursor, phase, consumed, publishedSeq

vars == <<slots, slotReaders, nextSeq, claimed, writeBuffer,
          cursor, phase, consumed, publishedSeq>>

IndexOf(sequence) == sequence % Size
MinCursor ==
  CHOOSE m \in {cursor[r] : r \in Consumers} :
    \A r \in Consumers : m <= cursor[r]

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

Init ==
  /\ slots = [i \in Indices |-> -1]
  /\ slotReaders = [i \in Indices |-> {}]
  /\ nextSeq = 0
  /\ claimed = [w \in Producers |-> -1]
  /\ writeBuffer = [w \in Producers |-> <<>>]
  /\ cursor = [r \in Consumers |-> -1]
  /\ phase = [a \in Participants |-> "idle"]
  /\ consumed = [r \in Consumers |-> <<>>]
  /\ publishedSeq = {}

BeginWrite(writer) ==
  /\ writer \in Producers
  /\ phase[writer] = "idle"
  /\ writeBuffer[writer] = <<>>
  /\ nextSeq < MaxSeq
  /\ MinCursor >= nextSeq - Size
  /\ claimed' = [claimed EXCEPT ![writer] = nextSeq]
  /\ nextSeq' = nextSeq + 1
  /\ phase' = [phase EXCEPT ![writer] = "buffered"]
  /\ UNCHANGED <<slots, slotReaders, writeBuffer, cursor, consumed,
                 publishedSeq>>

BufferWrite(writer) ==
  /\ writer \in Producers
  /\ phase[writer] = "buffered"
  /\ claimed[writer] \in Sequences
  /\ writeBuffer[writer] = <<>>
  /\ writeBuffer' =
       [writeBuffer EXCEPT ![writer] = Append(@, claimed[writer])]
  /\ slots' = [slots EXCEPT ![claimed[writer] % Size] = claimed[writer]]
  /\ publishedSeq' = publishedSeq \cup {claimed[writer]}
  /\ phase' = [phase EXCEPT ![writer] = "draining"]
  /\ UNCHANGED <<slotReaders, nextSeq, claimed, cursor, consumed>>

FlushRelease(writer) ==
  /\ writer \in Producers
  /\ writeBuffer[writer] # <<>>
  /\ LET sequence == Head(writeBuffer[writer])
         index == IndexOf(sequence)
     IN /\ slotReaders[index] = {}
        /\ slots' = [slots EXCEPT ![index] = sequence]
        /\ publishedSeq' = publishedSeq \cup {sequence}
        /\ writeBuffer' =
             [writeBuffer EXCEPT ![writer] = Tail(@)]
  /\ UNCHANGED <<slotReaders, nextSeq, claimed, cursor, phase, consumed>>

FinishWrite(writer) ==
  /\ writer \in Producers
  /\ phase[writer] = "draining"
  /\ writeBuffer[writer] = <<>>
  /\ phase' = [phase EXCEPT ![writer] = "idle"]
  /\ UNCHANGED <<slots, slotReaders, nextSeq, claimed, writeBuffer,
                 cursor, consumed, publishedSeq>>

BeginRead(reader) ==
  /\ reader \in Consumers
  /\ phase[reader] = "idle"
  /\ LET sequence == cursor[reader] + 1
         index == IndexOf(sequence)
     IN /\ sequence < nextSeq
        /\ sequence \in publishedSeq
        /\ slots[index] = sequence
        /\ slotReaders' =
             [slotReaders EXCEPT ![index] = @ \cup {reader}]
        /\ consumed' =
             [consumed EXCEPT ![reader] = Append(@, sequence)]
  /\ phase' = [phase EXCEPT ![reader] = "reading"]
  /\ UNCHANGED <<slots, nextSeq, claimed, writeBuffer, cursor,
                 publishedSeq>>

EndRead(reader) ==
  /\ reader \in Consumers
  /\ phase[reader] = "reading"
  /\ LET sequence == cursor[reader] + 1
         index == IndexOf(sequence)
     IN /\ reader \in slotReaders[index]
        /\ slotReaders' =
             [slotReaders EXCEPT ![index] = @ \ {reader}]
        /\ cursor' = [cursor EXCEPT ![reader] = sequence]
  /\ phase' = [phase EXCEPT ![reader] = "idle"]
  /\ UNCHANGED <<slots, nextSeq, claimed, writeBuffer, consumed,
                 publishedSeq>>

Next ==
  \/ \E w \in Producers :
       BeginWrite(w) \/ BufferWrite(w) \/ FlushRelease(w) \/ FinishWrite(w)
  \/ \E r \in Consumers : BeginRead(r) \/ EndRead(r)

Fairness ==
  /\ \A w \in Producers :
       /\ WF_vars(BufferWrite(w))
       /\ SF_vars(FlushRelease(w))
       /\ WF_vars(FinishWrite(w))
  /\ \A r \in Consumers :
       /\ WF_vars(BeginRead(r))
       /\ WF_vars(EndRead(r))

Spec == Init /\ [][Next]_vars /\ Fairness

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
