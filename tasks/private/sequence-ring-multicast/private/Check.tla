------------------------------- MODULE Check -------------------------------
EXTENDS Solution

Obs == <<slots, slotReaders, slotWriters, nextSeq, claimed,
         publishedParity, cursor, phase, consumed, publishedSeq>>

HiddenIndices == 0..(Size - 1)
HiddenSequences == 0..(MaxSeq - 1)
HiddenIndex(sequence) == sequence % Size

HiddenNoDataRaces ==
    \A i \in HiddenIndices :
      /\ Cardinality(slotWriters[i]) <= 1
      /\ slotWriters[i] # {} => slotReaders[i] = {}

HiddenOrderedHistories ==
    \A r \in Consumers :
      /\ cursor[r] =
           IF phase[r] = "advance"
             THEN Len(consumed[r]) - 1
             ELSE Len(consumed[r]) - 2
      /\ \A j \in 1..Len(consumed[r]) :
           consumed[r][j] = j - 1

HiddenAccessDiscipline ==
    /\ \A i \in HiddenIndices :
         \A w \in slotWriters[i] :
           /\ phase[w] = "access"
           /\ claimed[w] \in HiddenSequences
           /\ HiddenIndex(claimed[w]) = i
           /\ slots[i] = claimed[w]
    /\ \A i \in HiddenIndices :
         \A r \in slotReaders[i] :
           /\ phase[r] = "access"
           /\ HiddenIndex(cursor[r] + 1) = i
    /\ \A w \in Producers :
         phase[w] = "access" =>
           w \in slotWriters[HiddenIndex(claimed[w])]
    /\ \A r \in Consumers :
         phase[r] = "access" =>
           r \in slotReaders[HiddenIndex(cursor[r] + 1)]

HiddenPublicationDiscipline ==
    /\ publishedSeq \subseteq 0..(nextSeq - 1)
    /\ \A i \in HiddenIndices :
         slotWriters[i] # {} => slots[i] \notin publishedSeq

HiddenSafety ==
    /\ TypeOK
    /\ HiddenNoDataRaces
    /\ HiddenOrderedHistories
    /\ HiddenAccessDiscipline
    /\ HiddenPublicationDiscipline

HiddenPrefixPublished(sequence) ==
    0..sequence \subseteq publishedSeq

HiddenLiveness ==
    \A r \in Consumers, sequence \in HiddenSequences :
      HiddenPrefixPublished(sequence) ~>
        (Len(consumed[r]) >= sequence + 1)

WritingExists == \E w \in Producers : phase[w] = "access"
PublishedExists == publishedSeq # {}
ReadingExists == \E r \in Consumers : phase[r] = "access"
ConsumedExists == \E r \in Consumers : consumed[r] # <<>>
WrappedExists == \E sequence \in publishedSeq : sequence >= Size

NoWriting == ~WritingExists
NoPublished == ~PublishedExists
NoReading == ~ReadingExists
NoConsumed == ~ConsumedExists
NoWrapped == ~WrappedExists

UnfairSpec == Init /\ [][Next]_Obs

OnlyEndReadFairness ==
    \A r \in Consumers : WF_Obs(EndRead(r))
NoBeginReadFairSpec == Init /\ [][Next]_Obs /\ OnlyEndReadFairness

OnlyBeginReadFairness ==
    \A r \in Consumers : WF_Obs(BeginRead(r))
NoEndReadFairSpec == Init /\ [][Next]_Obs /\ OnlyBeginReadFairness

=============================================================================
