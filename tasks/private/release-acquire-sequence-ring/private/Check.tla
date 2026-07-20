-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, Naturals, Integers, FiniteSets, Sequences

HiddenVars == <<slots, slotReaders, nextSeq, claimed, writeBuffer,
                cursor, phase, consumed, publishedSeq>>

HiddenOrdered ==
  \A r \in Consumers :
    /\ cursor[r] =
         IF phase[r] = "reading"
         THEN Len(consumed[r]) - 2
         ELSE Len(consumed[r]) - 1
    /\ \A j \in 1..Len(consumed[r]) : consumed[r][j] = j - 1

HiddenBuffers ==
  \A w \in Producers :
    /\ Len(writeBuffer[w]) <= 1
    /\ (phase[w] = "buffered" => writeBuffer[w] = <<>>)
    /\ (writeBuffer[w] # <<>> => phase[w] = "draining")

HiddenAcquire ==
  \A r \in Consumers :
    phase[r] = "reading" =>
      LET sequence == cursor[r] + 1
          index == sequence % Size
      IN /\ sequence \in publishedSeq
         /\ slots[index] = sequence
         /\ r \in slotReaders[index]

HiddenSafety == TypeOK /\ HiddenOrdered /\ HiddenBuffers /\ HiddenAcquire

ReachClaimed == nextSeq > 0 /\ \E w \in Producers : phase[w] = "buffered"
ReachBuffered == \E w \in Producers : writeBuffer[w] # <<>>
ReachPublished == publishedSeq # {}
ReachPublicationGap == 1 \in publishedSeq /\ 0 \notin publishedSeq
ReachReading == \E r \in Consumers : phase[r] = "reading"
ReachConsumed == \E r \in Consumers : cursor[r] >= 0
ReachWrapped == nextSeq > Size /\ \E r \in Consumers : cursor[r] >= 0

NoClaimed == ~ReachClaimed
NoBuffered == ~ReachBuffered
NoPublished == ~ReachPublished
NoPublicationGap == ~ReachPublicationGap
NoReading == ~ReachReading
NoConsumed == ~ReachConsumed
NoWrapped == ~ReachWrapped

HiddenPrefixPublished(sequence) == 0..sequence \subseteq publishedSeq
HiddenLiveness ==
  /\ \A w \in Producers :
       /\ (phase[w] # "idle") ~> (phase[w] = "idle")
       /\ (writeBuffer[w] # <<>>) ~> (writeBuffer[w] = <<>>)
  /\ \A r \in Consumers :
       (phase[r] = "reading") ~> (phase[r] = "idle")
  /\ \A r \in Consumers, sequence \in 0..(MaxSeq - 1) :
       HiddenPrefixPublished(sequence) ~>
         (Len(consumed[r]) >= sequence + 1)

HiddenRequiredFairness ==
  /\ \A w \in Producers :
       /\ WF_HiddenVars(BufferWrite(w))
       /\ SF_HiddenVars(FlushRelease(w))
       /\ WF_HiddenVars(FinishWrite(w))
  /\ \A r \in Consumers :
       /\ WF_HiddenVars(BeginRead(r))
       /\ WF_HiddenVars(EndRead(r))

FairSpec ==
  Init /\ [][Next]_HiddenVars /\ HiddenRequiredFairness
UnfairSpec == Init /\ [][Next]_HiddenVars
NoFlushSpec ==
  /\ Init /\ [][Next]_HiddenVars
  /\ \A w \in Producers :
       /\ WF_HiddenVars(BufferWrite(w))
       /\ WF_HiddenVars(FinishWrite(w))
  /\ \A r \in Consumers :
       /\ WF_HiddenVars(BeginRead(r))
       /\ WF_HiddenVars(EndRead(r))
NoBeginReadSpec ==
  /\ Init /\ [][Next]_HiddenVars
  /\ \A w \in Producers :
       /\ WF_HiddenVars(BufferWrite(w))
       /\ SF_HiddenVars(FlushRelease(w))
       /\ WF_HiddenVars(FinishWrite(w))
  /\ \A r \in Consumers : WF_HiddenVars(EndRead(r))
NoEndReadSpec ==
  /\ Init /\ [][Next]_HiddenVars
  /\ \A w \in Producers :
       /\ WF_HiddenVars(BufferWrite(w))
       /\ SF_HiddenVars(FlushRelease(w))
       /\ WF_HiddenVars(FinishWrite(w))
  /\ \A r \in Consumers : WF_HiddenVars(BeginRead(r))

=============================================================================
