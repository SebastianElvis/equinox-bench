------------------------------- MODULE Check -------------------------------
EXTENDS Solution, Naturals, Sequences, FiniteSets

HiddenVars ==
    <<phase,
      head, tail, chain,
      allocated, payload, next, generation,
      hazardPrimary, hazardNext,
      savedHead, savedHeadGen,
      savedTail, savedTailGen,
      savedNext, savedNextGen,
      newNode, pendingValue, result,
      retired, scanCandidates, scanRemaining, scanSeen,
      pushes, pops, contents>>

HiddenPhases ==
    {"idle",
     "pushProtectTail", "pushValidateTail", "pushReadNext",
     "pushCAS", "pushFinish",
     "popProtectHead", "popValidateHead", "popReadNext",
     "popProtectNext", "popValidateNext", "popReadTail",
     "popCAS", "popEmpty", "popRetire",
     "scan"}

HQueueNodes == {chain[i] : i \in DOMAIN chain}
HRetiredNodes == UNION {retired[p] : p \in Proc}
HPendingNodes ==
    {newNode[p] :
        p \in
            {q \in Proc :
                phase[q] \in
                    {"pushProtectTail", "pushValidateTail",
                     "pushReadNext", "pushCAS"}}} \ {None}
HDetachedNodes ==
    {savedHead[p] : p \in {q \in Proc : phase[q] = "popRetire"}}
HRealTail == chain[Len(chain)]
ExpectedContents ==
    [i \in 1..(Len(chain) - 1) |-> payload[chain[i + 1]]]

HiddenTypeOK ==
    /\ phase \in [Proc -> HiddenPhases]
    /\ head \in Node
    /\ tail \in Node
    /\ chain \in Seq(Node)
    /\ Len(chain) >= 1
    /\ allocated \subseteq Node
    /\ payload \in [Node -> Value \cup {None}]
    /\ next \in [Node -> Node \cup {None}]
    /\ generation \in [Node -> Nat]
    /\ hazardPrimary \in [Proc -> Node \cup {None}]
    /\ hazardNext \in [Proc -> Node \cup {None}]
    /\ savedHead \in [Proc -> Node \cup {None}]
    /\ savedHeadGen \in [Proc -> Nat]
    /\ savedTail \in [Proc -> Node \cup {None}]
    /\ savedTailGen \in [Proc -> Nat]
    /\ savedNext \in [Proc -> Node \cup {None}]
    /\ savedNextGen \in [Proc -> Nat]
    /\ newNode \in [Proc -> Node \cup {None}]
    /\ pendingValue \in [Proc -> Value \cup {None}]
    /\ result \in [Proc -> Value \cup {Empty, None}]
    /\ retired \in [Proc -> SUBSET Node]
    /\ scanCandidates \in [Proc -> SUBSET Node]
    /\ scanRemaining \in [Proc -> SUBSET Proc]
    /\ scanSeen \in [Proc -> SUBSET Node]
    /\ pushes \in [Proc -> 0..MaxPush]
    /\ pops \in [Proc -> 0..MaxPop]
    /\ contents \in Seq(Value)

HiddenShape ==
    /\ Len(chain) = Cardinality(HQueueNodes)
    /\ head = chain[1]
    /\ HQueueNodes \subseteq allocated
    /\ tail \in HQueueNodes
    /\ next[HRealTail] = None
    /\ \A i \in 1..(Len(chain) - 1) :
          next[chain[i]] = chain[i + 1]
    /\ tail = HRealTail
       \/ /\ Len(chain) >= 2
          /\ tail = chain[Len(chain) - 1]
    /\ contents = ExpectedContents
    /\ \A i \in 2..Len(chain) : payload[chain[i]] \in Value

HiddenOwnership ==
    /\ allocated =
          HQueueNodes \cup HRetiredNodes \cup HPendingNodes \cup HDetachedNodes
    /\ HRetiredNodes \cap HQueueNodes = {}
    /\ HPendingNodes \cap (HQueueNodes \cup HRetiredNodes \cup HDetachedNodes) = {}
    /\ \A p, q \in Proc : p # q => retired[p] \cap retired[q] = {}
    /\ \A p \in Proc :
          /\ scanCandidates[p] \subseteq retired[p]
          /\ phase[p] = "idle" =>
                /\ hazardPrimary[p] = None
                /\ hazardNext[p] = None
                /\ newNode[p] = None
                /\ pendingValue[p] = None
                /\ scanCandidates[p] = {}
                /\ scanRemaining[p] = {}
                /\ scanSeen[p] = {}

HiddenValidatedAccess ==
    /\ \A p \in Proc :
          phase[p] \in {"pushReadNext", "pushCAS", "pushFinish"}
             => /\ savedTail[p] \in allocated
                /\ hazardPrimary[p] = savedTail[p]
                /\ generation[savedTail[p]] = savedTailGen[p]
    /\ \A p \in Proc :
          phase[p] \in
              {"popReadNext", "popProtectNext", "popValidateNext",
               "popReadTail", "popCAS", "popRetire"}
             => /\ savedHead[p] \in allocated
                /\ hazardPrimary[p] = savedHead[p]
                /\ generation[savedHead[p]] = savedHeadGen[p]
    /\ \A p \in Proc :
          phase[p] \in {"popReadTail", "popCAS", "popRetire"}
          /\ savedNext[p] # None
             => /\ savedNext[p] \in allocated
                /\ hazardNext[p] = savedNext[p]
                /\ generation[savedNext[p]] = savedNextGen[p]

HiddenSafety ==
    /\ HiddenTypeOK
    /\ HiddenShape
    /\ HiddenOwnership
    /\ HiddenValidatedAccess
    /\ \A n \in Node :
          generation[n] <= Cardinality(Proc) * MaxPush

ReachPending ==
    \E p \in Proc :
        /\ newNode[p] \in allocated \ HQueueNodes
        /\ phase[p] = "pushProtectTail"

ReachLinked == contents # <<>>
ReachTailLag == Len(chain) >= 2 /\ tail = chain[Len(chain) - 1]
ReachRetired == HRetiredNodes # {}
ReachCompletedScan ==
    \E p \in Proc :
        /\ phase[p] = "scan"
        /\ scanRemaining[p] = {}
        /\ scanCandidates[p] # {}
ReachReuse ==
    \E n \in allocated : generation[n] >= 2

NotReachPending == ~ReachPending
NotReachLinked == ~ReachLinked
NotReachTailLag == ~ReachTailLag
NotReachRetired == ~ReachRetired
NotReachCompletedScan == ~ReachCompletedScan
NotReachReuse == ~ReachReuse

WorkerStep(p) ==
    \/ \E value \in Value : BeginPush(p, value)
    \/ ProtectTail(p)
    \/ ValidateTail(p)
    \/ ReadTailNext(p)
    \/ PushCAS(p)
    \/ FinishPush(p)
    \/ BeginPop(p)
    \/ ProtectHead(p)
    \/ ValidateHead(p)
    \/ ReadHeadNext(p)
    \/ ProtectNext(p)
    \/ ValidateNext(p)
    \/ ReadTail(p)
    \/ PopCAS(p)
    \/ FinishEmpty(p)
    \/ RetireHead(p)
    \/ BeginScan(p)

ScanStep(p) ==
    \/ \E q \in Proc : ObserveHazards(p, q)
    \/ \E n \in Node : Reclaim(p, n)
    \/ FinishScan(p)

FairSpec ==
    /\ Init
    /\ [][Next]_HiddenVars
    /\ \A p \in Proc : WF_HiddenVars(WorkerStep(p))
    /\ \A p \in Proc : WF_HiddenVars(ScanStep(p))

UnfairSpec == Init /\ [][Next]_HiddenVars

NoScanFairSpec ==
    /\ Init
    /\ [][Next]_HiddenVars
    /\ \A p \in Proc : WF_HiddenVars(WorkerStep(p))

NoWorkerFairSpec ==
    /\ Init
    /\ [][Next]_HiddenVars
    /\ \A p \in Proc : WF_HiddenVars(ScanStep(p))

HiddenProgress ==
    \A p \in Proc : [](phase[p] # "idle" => <>(phase[p] = "idle"))

HiddenCandidateProgress == HiddenProgress

HiddenRequiredFairness ==
    /\ \A p \in Proc : WF_HiddenVars(WorkerStep(p))
    /\ \A p \in Proc : WF_HiddenVars(ScanStep(p))

=============================================================================
