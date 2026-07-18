-------------------------------- MODULE Check --------------------------------
EXTENDS Solution, Naturals, Sequences, FiniteSets

Obs == <<pending, granted, order, wanted, owned, mail>>
HiddenMessage ==
    [kind : {"request", "allocate", "return"},
     client : Client,
     resources : SUBSET Resource]
HiddenRange(f) == {f[x] : x \in DOMAIN f}
HiddenAvailable == Resource \ UNION {granted[c] : c \in Client}

HiddenRequestMessages(c) ==
    {m.resources : m \in {x \in mail :
       x.kind = "request" /\ x.client = c}}
HiddenAllocateMessages(c) ==
    {m.resources : m \in {x \in mail :
       x.kind = "allocate" /\ x.client = c}}
HiddenReturnMessages(c) ==
    {m.resources : m \in {x \in mail :
       x.kind = "return" /\ x.client = c}}

HiddenMutex ==
    /\ \A c1, c2 \in Client :
         c1 # c2 => granted[c1] \cap granted[c2] = {}
    /\ \A c1, c2 \in Client :
         c1 # c2 => owned[c1] \cap owned[c2] = {}

HiddenSchedule ==
    /\ Len(order) = Cardinality(HiddenRange(order))
    /\ \A i \in DOMAIN order : pending[order[i]] # {}
    /\ \A i \in DOMAIN order :
         \A j \in 1..(i - 1) :
           granted[order[i]] \cap pending[order[j]] = {}

HiddenConservation ==
    \A c \in Client :
      /\ Cardinality(HiddenRequestMessages(c)) <= 1
      /\ wanted[c] =
           pending[c] \cup UNION HiddenRequestMessages(c) \cup
           UNION HiddenAllocateMessages(c)
      /\ granted[c] =
           owned[c] \cup UNION HiddenAllocateMessages(c) \cup
           UNION HiddenReturnMessages(c)

HiddenSafety == TypeOK /\ HiddenMutex /\ HiddenSchedule /\ HiddenConservation

HiddenLiveness ==
    /\ \A c \in Client : (wanted[c] = {}) ~> (owned[c] = {})
    /\ \A c \in Client, r \in Resource :
         (r \in wanted[c]) ~> (r \in owned[c])
    /\ \A c \in Client : []<>(wanted[c] = {})

HiddenRequiredFairness ==
    /\ \A c \in Client : WF_Obs(wanted[c] = {} /\ Return(c, owned[c]))
    /\ \A c \in Client :
         WF_Obs(\E rs \in SUBSET Resource : Allocate(c, rs))
    /\ WF_Obs(Schedule)
    /\ \A m \in HiddenMessage :
         /\ WF_Obs(RReq(m))
         /\ WF_Obs(RAlloc(m))
         /\ WF_Obs(RRet(m))

FairSpec == Init /\ [][Next]_Obs /\ HiddenRequiredFairness
UnfairSpec == Init /\ [][Next]_Obs

NoScheduleFairness ==
    /\ \A c \in Client : WF_Obs(wanted[c] = {} /\ Return(c, owned[c]))
    /\ \A c \in Client :
         WF_Obs(\E rs \in SUBSET Resource : Allocate(c, rs))
    /\ \A m \in HiddenMessage :
         /\ WF_Obs(RReq(m))
         /\ WF_Obs(RAlloc(m))
         /\ WF_Obs(RRet(m))
NoScheduleFairSpec == Init /\ [][Next]_Obs /\ NoScheduleFairness

NoAllocateFairness ==
    /\ \A c \in Client : WF_Obs(wanted[c] = {} /\ Return(c, owned[c]))
    /\ WF_Obs(Schedule)
    /\ \A m \in HiddenMessage :
         /\ WF_Obs(RReq(m))
         /\ WF_Obs(RAlloc(m))
         /\ WF_Obs(RRet(m))
NoAllocateFairSpec == Init /\ [][Next]_Obs /\ NoAllocateFairness

NoReceiveAllocateFairness ==
    /\ \A c \in Client : WF_Obs(wanted[c] = {} /\ Return(c, owned[c]))
    /\ \A c \in Client :
         WF_Obs(\E rs \in SUBSET Resource : Allocate(c, rs))
    /\ WF_Obs(Schedule)
    /\ \A m \in HiddenMessage :
         /\ WF_Obs(RReq(m))
         /\ WF_Obs(RRet(m))
NoReceiveAllocateFairSpec ==
    Init /\ [][Next]_Obs /\ NoReceiveAllocateFairness

NoReturnFairness ==
    /\ \A c \in Client :
         WF_Obs(\E rs \in SUBSET Resource : Allocate(c, rs))
    /\ WF_Obs(Schedule)
    /\ \A m \in HiddenMessage :
         /\ WF_Obs(RReq(m))
         /\ WF_Obs(RAlloc(m))
         /\ WF_Obs(RRet(m))
NoReturnFairSpec == Init /\ [][Next]_Obs /\ NoReturnFairness

NoReceiveReturnFairness ==
    /\ \A c \in Client : WF_Obs(wanted[c] = {} /\ Return(c, owned[c]))
    /\ \A c \in Client :
         WF_Obs(\E rs \in SUBSET Resource : Allocate(c, rs))
    /\ WF_Obs(Schedule)
    /\ \A m \in HiddenMessage :
         /\ WF_Obs(RReq(m))
         /\ WF_Obs(RAlloc(m))
NoReceiveReturnFairSpec == Init /\ [][Next]_Obs /\ NoReceiveReturnFairness

RequestReached ==
    \E c \in Client : wanted[c] # {} /\ pending[c] = {}
RReqReached == \E c \in Client : pending[c] # {} /\ order = <<>>
ScheduleReached == Len(order) > 0
AllocateReached ==
    \E c \in Client : granted[c] # {} /\ owned[c] = {}
RAllocReached == \E c \in Client : owned[c] # {}
ReturnReached ==
    \E m \in mail : m.kind = "return"
RRetReached ==
    \E c, d \in Client :
      /\ c # d
      /\ wanted[c] = {}
      /\ owned[c] = {}
      /\ granted[c] = {}
      /\ pending[d] # {}

NoRequest == ~RequestReached
NoRReq == ~RReqReached
NoSchedule == ~ScheduleReached
NoAllocate == ~AllocateReached
NoRAlloc == ~RAllocReached
NoReturn == ~ReturnReached
NoRRet == ~RRetReached

=============================================================================
