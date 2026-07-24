------------------------------- MODULE Check -------------------------------
EXTENDS Solution

Obs == <<readers, writers, waiting>>
HiddenRequest == {"read", "write"} \X Actor

HQueued(mode) ==
    {waiting[i][2] :
       i \in {j \in DOMAIN waiting : waiting[j][1] = mode}}

HiddenSafety ==
    /\ Actor # {}
    /\ readers \subseteq Actor
    /\ writers \subseteq Actor
    /\ waiting \in Seq(HiddenRequest)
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
    /\ \E a \in Actor : a \in HQueued("read")
    /\ \E a \in Actor : a \in HQueued("write")

NoReader == ~ReaderExists
NoWriter == ~WriterExists
NoBothModes == ~QueueHasBothModes

HiddenLiveness ==
    /\ \A a \in Actor : []<>(a \in readers) /\ []<>(a \notin readers)
    /\ \A a \in Actor : []<>(a \in writers) /\ []<>(a \notin writers)

UnfairSpec == Init /\ [][Next]_Obs

NoAdmitFairness ==
    /\ \A a \in Actor :
         WF_Obs(RequestRead(a)) /\ WF_Obs(RequestWrite(a))
    /\ \A a \in Actor : WF_Obs(Finish(a))
NoAdmitFairSpec == Init /\ [][Next]_Obs /\ NoAdmitFairness

NoFinishFairness ==
    /\ \A a \in Actor :
         WF_Obs(RequestRead(a)) /\ WF_Obs(RequestWrite(a))
    /\ WF_Obs(Admit)
NoFinishFairSpec == Init /\ [][Next]_Obs /\ NoFinishFairness

=============================================================================
