------------------------------- MODULE Check -------------------------------
EXTENDS Solution

Obs == <<readers, writers, waiting>>

HiddenSafety ==
    /\ TypeOK
    /\ ~(readers # {} /\ writers # {})
    /\ Cardinality(writers) <= 1
    /\ \A a \in Actor :
         /\ Cardinality({i \in DOMAIN waiting :
                           waiting[i] = <<"read", a>>}) <= 1
         /\ Cardinality({i \in DOMAIN waiting :
                           waiting[i] = <<"write", a>>}) <= 1

ReaderExists == readers # {}
WriterExists == writers # {}
QueueHasBothModes ==
    /\ \E a \in Actor : a \in Queued("read")
    /\ \E a \in Actor : a \in Queued("write")

NoReader == ~ReaderExists
NoWriter == ~WriterExists
NoBothModes == ~QueueHasBothModes

HiddenLiveness ==
    /\ \A a \in Actor : []<>(a \in readers) /\ []<>(a \notin readers)
    /\ \A a \in Actor : []<>(a \in writers) /\ []<>(a \notin writers)

UnfairSpec == Init /\ [][Next]_Obs

=============================================================================
