------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Integers, FiniteSets, Sequences

CONSTANTS Producers, Consumers, Size, MaxSeq

Participants == Producers \cup Consumers
Indices == 0..(Size - 1)
Sequences == 0..(MaxSeq - 1)
Phases == {"advance", "access"}

VARIABLES slots, slotReaders, slotWriters, nextSeq, claimed,
          publishedParity, cursor, phase, consumed, publishedSeq

vars == <<slots, slotReaders, slotWriters, nextSeq, claimed,
          publishedParity, cursor, phase, consumed, publishedSeq>>

IndexOf(sequence) == sequence % Size
RoundOf(sequence) == sequence \div Size
ExpectedParity(sequence) == RoundOf(sequence) % 2 = 0

IsPublished(sequence) ==
    /\ sequence \in Sequences
    /\ publishedParity[IndexOf(sequence)] = ExpectedParity(sequence)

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

Init ==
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

BeginWrite(writer) ==
    /\ writer \in Producers
    /\ phase[writer] = "advance"
    /\ nextSeq < MaxSeq
    /\ LET sequence == nextSeq
           index == IndexOf(sequence)
       IN /\ MinCursor >= sequence - Size
          /\ slotReaders[index] = {}
          /\ slotWriters[index] = {}
          /\ slots' = [slots EXCEPT ![index] = sequence + 1]
          /\ slotWriters' =
               [slotWriters EXCEPT ![index] = @ \cup {writer}]
          /\ claimed' = [claimed EXCEPT ![writer] = sequence]
    /\ nextSeq' = nextSeq + 1
    /\ phase' = [phase EXCEPT ![writer] = "access"]
    /\ UNCHANGED <<slotReaders, publishedParity, cursor, consumed,
                   publishedSeq>>

EndWrite(writer) ==
    /\ writer \in Producers
    /\ phase[writer] = "access"
    /\ claimed[writer] \in Sequences
    /\ LET sequence == claimed[writer]
           index == IndexOf(sequence)
       IN /\ writer \in slotWriters[index]
          /\ slotWriters' =
               [slotWriters EXCEPT ![index] = @ \ {writer}]
          /\ publishedParity' =
               [publishedParity EXCEPT ![index] = ~@]
          /\ publishedSeq' = publishedSeq \cup {sequence}
    /\ phase' = [phase EXCEPT ![writer] = "advance"]
    /\ UNCHANGED <<slots, slotReaders, nextSeq, claimed, cursor, consumed>>

BeginRead(reader) ==
    /\ reader \in Consumers
    /\ phase[reader] = "advance"
    /\ LET sequence == cursor[reader] + 1
           index == IndexOf(sequence)
       IN /\ sequence < nextSeq
          /\ IsPublished(sequence)
          /\ slotWriters[index] = {}
          /\ slotReaders' =
               [slotReaders EXCEPT ![index] = @ \cup {reader}]
          /\ consumed' =
               [consumed EXCEPT ![reader] = Append(@, slots[index])]
    /\ phase' = [phase EXCEPT ![reader] = "access"]
    /\ UNCHANGED <<slots, slotWriters, nextSeq, claimed, publishedParity,
                   cursor, publishedSeq>>

EndRead(reader) ==
    /\ reader \in Consumers
    /\ phase[reader] = "access"
    /\ LET sequence == cursor[reader] + 1
           index == IndexOf(sequence)
       IN /\ reader \in slotReaders[index]
          /\ slotReaders' =
               [slotReaders EXCEPT ![index] = @ \ {reader}]
          /\ cursor' = [cursor EXCEPT ![reader] = sequence]
    /\ phase' = [phase EXCEPT ![reader] = "advance"]
    /\ UNCHANGED <<slots, slotWriters, nextSeq, claimed, publishedParity,
                   consumed, publishedSeq>>

Next ==
    \/ \E w \in Producers : BeginWrite(w) \/ EndWrite(w)
    \/ \E r \in Consumers : BeginRead(r) \/ EndRead(r)

Fairness ==
    /\ \A r \in Consumers : WF_vars(BeginRead(r))
    /\ \A r \in Consumers : WF_vars(EndRead(r))

Spec == Init /\ [][Next]_vars /\ Fairness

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
