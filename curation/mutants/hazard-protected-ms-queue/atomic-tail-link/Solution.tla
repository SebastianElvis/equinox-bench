------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, Sequences, FiniteSets, TLC

CONSTANTS Proc, Node, Value, None, Empty, MaxPush, MaxPop

ASSUME /\ Cardinality(Proc) = 2
       /\ Cardinality(Node) >= 3
       /\ Value # {}
       /\ None \notin Node \cup Value
       /\ Empty \notin Node \cup Value \cup {None}
       /\ MaxPush \in Nat \ {0}
       /\ MaxPop \in Nat \ {0}

VARIABLES phase,
    head, tail, chain,
    allocated, payload, next, generation,
    hazardPrimary, hazardNext,
    savedHead, savedHeadGen,
    savedTail, savedTailGen,
    savedNext, savedNextGen,
    newNode, pendingValue, result,
    retired, scanCandidates, scanRemaining, scanSeen,
    pushes, pops, contents

vars ==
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

Phases ==
    {"idle",
     "pushProtectTail", "pushValidateTail", "pushReadNext",
     "pushCAS", "pushFinish",
     "popProtectHead", "popValidateHead", "popReadNext",
     "popProtectNext", "popValidateNext", "popReadTail",
     "popCAS", "popEmpty", "popRetire",
     "scan"}

SetAt(f, key, value) == [f EXCEPT ![key] = value]

QueueNodes == {chain[i] : i \in DOMAIN chain}
RetiredNodes == UNION {retired[p] : p \in Proc}
PendingNodes ==
    {newNode[p] :
        p \in
            {q \in Proc :
                phase[q] \in
                    {"pushProtectTail", "pushValidateTail",
                     "pushReadNext", "pushCAS"}}} \ {None}
DetachedNodes ==
    {savedHead[p] : p \in {q \in Proc : phase[q] = "popRetire"}}
RealTail == chain[Len(chain)]

ChainValues ==
    [i \in 1..(Len(chain) - 1) |-> payload[chain[i + 1]]]

TailProtected(p) ==
    /\ savedTail[p] \in allocated
    /\ hazardPrimary[p] = savedTail[p]
    /\ generation[savedTail[p]] = savedTailGen[p]

TailValid(p) ==
    /\ TailProtected(p)
    /\ tail = savedTail[p]

HeadProtected(p) ==
    /\ savedHead[p] \in allocated
    /\ hazardPrimary[p] = savedHead[p]
    /\ generation[savedHead[p]] = savedHeadGen[p]

HeadValid(p) ==
    /\ HeadProtected(p)
    /\ head = savedHead[p]
    /\ chain[1] = savedHead[p]

NextProtected(p) ==
    /\ HeadProtected(p)
    /\ IF savedNext[p] = None
          THEN hazardNext[p] = None
          ELSE /\ savedNext[p] \in allocated
               /\ hazardNext[p] = savedNext[p]
               /\ generation[savedNext[p]] = savedNextGen[p]

NextValid(p) ==
    /\ NextProtected(p)
    /\ head = savedHead[p]
    /\ chain[1] = savedHead[p]
    /\ next[savedHead[p]] = savedNext[p]

TypeOK ==
    /\ phase \in [Proc -> Phases]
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

StructuralSafety ==
    /\ Len(chain) = Cardinality(QueueNodes)
    /\ head = chain[1]
    /\ QueueNodes \subseteq allocated
    /\ tail \in QueueNodes
    /\ next[RealTail] = None
    /\ \A i \in 1..(Len(chain) - 1) :
          next[chain[i]] = chain[i + 1]
    /\ tail = RealTail
       \/ /\ Len(chain) >= 2
          /\ tail = chain[Len(chain) - 1]
    /\ contents = ChainValues
    /\ \A i \in 2..Len(chain) : payload[chain[i]] \in Value

OwnershipSafety ==
    /\ allocated =
          QueueNodes \cup RetiredNodes \cup PendingNodes \cup DetachedNodes
    /\ RetiredNodes \cap QueueNodes = {}
    /\ PendingNodes \cap (QueueNodes \cup RetiredNodes \cup DetachedNodes) = {}
    /\ \A p, q \in Proc : p # q => retired[p] \cap retired[q] = {}
    /\ \A p \in Proc :
          /\ scanSeen[p] \subseteq Node
          /\ scanCandidates[p] \subseteq retired[p]
          /\ scanRemaining[p] \subseteq Proc
          /\ phase[p] = "idle" =>
                /\ hazardPrimary[p] = None
                /\ hazardNext[p] = None
                /\ newNode[p] = None
                /\ pendingValue[p] = None
                /\ scanCandidates[p] = {}
                /\ scanRemaining[p] = {}
                /\ scanSeen[p] = {}

ValidatedAccessSafety ==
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

CounterSafety ==
    /\ \A p \in Proc :
          /\ pushes[p] <= MaxPush
          /\ pops[p] <= MaxPop
          /\ phase[p] \in
                {"pushProtectTail", "pushValidateTail", "pushReadNext",
                 "pushCAS", "pushFinish"} => pushes[p] < MaxPush
          /\ phase[p] \in
                {"popProtectHead", "popValidateHead", "popReadNext",
                 "popProtectNext", "popValidateNext", "popReadTail",
                 "popCAS", "popEmpty", "popRetire"} => pops[p] < MaxPop

Safety ==
    /\ TypeOK
    /\ StructuralSafety
    /\ OwnershipSafety
    /\ ValidatedAccessSafety
    /\ CounterSafety

StateConstraint ==
    \A n \in Node : generation[n] <= Cardinality(Proc) * MaxPush

Init ==
    \E sentinel \in Node :
        /\ phase = [p \in Proc |-> "idle"]
        /\ head = sentinel
        /\ tail = sentinel
        /\ chain = <<sentinel>>
        /\ allocated = {sentinel}
        /\ payload = [n \in Node |-> None]
        /\ next = [n \in Node |-> None]
        /\ generation = [n \in Node |-> IF n = sentinel THEN 1 ELSE 0]
        /\ hazardPrimary = [p \in Proc |-> None]
        /\ hazardNext = [p \in Proc |-> None]
        /\ savedHead = [p \in Proc |-> None]
        /\ savedHeadGen = [p \in Proc |-> 0]
        /\ savedTail = [p \in Proc |-> None]
        /\ savedTailGen = [p \in Proc |-> 0]
        /\ savedNext = [p \in Proc |-> None]
        /\ savedNextGen = [p \in Proc |-> 0]
        /\ newNode = [p \in Proc |-> None]
        /\ pendingValue = [p \in Proc |-> None]
        /\ result = [p \in Proc |-> None]
        /\ retired = [p \in Proc |-> {}]
        /\ scanCandidates = [p \in Proc |-> {}]
        /\ scanRemaining = [p \in Proc |-> {}]
        /\ scanSeen = [p \in Proc |-> {}]
        /\ pushes = [p \in Proc |-> 0]
        /\ pops = [p \in Proc |-> 0]
        /\ contents = <<>>

BeginPush(p, value) ==
    /\ p \in Proc
    /\ value \in Value
    /\ phase[p] = "idle"
    /\ pushes[p] < MaxPush
    /\ Node \ allocated # {}
    /\ \E fresh \in Node \ allocated :
          /\ phase' = SetAt(phase, p, "pushProtectTail")
          /\ allocated' = allocated \cup {fresh}
          /\ payload' = SetAt(payload, fresh, value)
          /\ next' = SetAt(next, fresh, None)
          /\ generation' =
                SetAt(generation, fresh, generation[fresh] + 1)
          /\ newNode' = SetAt(newNode, p, fresh)
          /\ pendingValue' = SetAt(pendingValue, p, value)
    /\ UNCHANGED
          <<head, tail, chain, hazardPrimary, hazardNext,
            savedHead, savedHeadGen, savedTail, savedTailGen,
            savedNext, savedNextGen, result, retired,
            scanCandidates, scanRemaining, scanSeen, pushes, pops, contents>>

ProtectTail(p) ==
    /\ p \in Proc
    /\ phase[p] = "pushProtectTail"
    /\ phase' = SetAt(phase, p, "pushValidateTail")
    /\ savedTail' = SetAt(savedTail, p, tail)
    /\ savedTailGen' = SetAt(savedTailGen, p, generation[tail])
    /\ hazardPrimary' = SetAt(hazardPrimary, p, tail)
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            hazardNext, savedHead, savedHeadGen, savedNext, savedNextGen,
            newNode, pendingValue, result, retired, scanCandidates, scanRemaining,
            scanSeen, pushes, pops, contents>>

ValidateTail(p) ==
    /\ p \in Proc
    /\ phase[p] = "pushValidateTail"
    /\ IF TailValid(p)
          THEN /\ phase' = SetAt(phase, p, "pushReadNext")
               /\ UNCHANGED hazardPrimary
          ELSE /\ phase' = SetAt(phase, p, "pushProtectTail")
               /\ hazardPrimary' = SetAt(hazardPrimary, p, None)
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            hazardNext, savedHead, savedHeadGen, savedTail, savedTailGen,
            savedNext, savedNextGen, newNode, pendingValue, result,
            retired, scanCandidates, scanRemaining, scanSeen, pushes, pops, contents>>

ReadTailNext(p) ==
    /\ p \in Proc
    /\ phase[p] = "pushReadNext"
    /\ TailProtected(p)
    /\ phase' = SetAt(phase, p, "pushCAS")
    /\ savedNext' = SetAt(savedNext, p, next[savedTail[p]])
    /\ savedNextGen' =
          SetAt(savedNextGen, p,
                IF next[savedTail[p]] = None
                   THEN 0
                   ELSE generation[next[savedTail[p]]])
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            hazardPrimary, hazardNext, savedHead, savedHeadGen,
            savedTail, savedTailGen, newNode, pendingValue, result,
            retired, scanCandidates, scanRemaining, scanSeen, pushes, pops, contents>>

PushCAS(p) ==
    /\ p \in Proc
    /\ phase[p] = "pushCAS"
    /\ newNode[p] \in allocated
    /\ IF ~TailValid(p) \/ next[savedTail[p]] # savedNext[p]
          THEN /\ phase' = SetAt(phase, p, "pushProtectTail")
               /\ hazardPrimary' = SetAt(hazardPrimary, p, None)
               /\ UNCHANGED <<tail, chain, next, contents>>
          ELSE IF savedNext[p] = None
            THEN /\ phase' = SetAt(phase, p, "pushFinish")
                 /\ next' = SetAt(next, savedTail[p], newNode[p])
                 /\ chain' = Append(chain, newNode[p])
                 /\ contents' = Append(contents, pendingValue[p])
                 /\ tail' = newNode[p]
                 /\ UNCHANGED hazardPrimary
            ELSE /\ savedNext[p] \in allocated
                 /\ tail' = savedNext[p]
                 /\ phase' = SetAt(phase, p, "pushProtectTail")
                 /\ hazardPrimary' = SetAt(hazardPrimary, p, None)
                 /\ UNCHANGED <<chain, next, contents>>
    /\ UNCHANGED
          <<head, allocated, payload, generation, hazardNext,
            savedHead, savedHeadGen, savedTail, savedTailGen,
            savedNext, savedNextGen, newNode, pendingValue, result,
            retired, scanCandidates, scanRemaining, scanSeen, pushes, pops>>

FinishPush(p) ==
    /\ p \in Proc
    /\ phase[p] = "pushFinish"
    /\ phase' = SetAt(phase, p, "idle")
    /\ tail' = IF tail = savedTail[p] THEN newNode[p] ELSE tail
    /\ hazardPrimary' = SetAt(hazardPrimary, p, None)
    /\ newNode' = SetAt(newNode, p, None)
    /\ pendingValue' = SetAt(pendingValue, p, None)
    /\ pushes' = SetAt(pushes, p, pushes[p] + 1)
    /\ UNCHANGED
          <<head, chain, allocated, payload, next, generation,
            hazardNext, savedHead, savedHeadGen, savedTail, savedTailGen,
            savedNext, savedNextGen, result, retired,
            scanCandidates, scanRemaining, scanSeen, pops, contents>>

BeginPop(p) ==
    /\ p \in Proc
    /\ phase[p] = "idle"
    /\ pops[p] < MaxPop
    /\ phase' = SetAt(phase, p, "popProtectHead")
    /\ result' = SetAt(result, p, None)
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            hazardPrimary, hazardNext, savedHead, savedHeadGen,
            savedTail, savedTailGen, savedNext, savedNextGen,
            newNode, pendingValue, retired, scanCandidates, scanRemaining, scanSeen,
            pushes, pops, contents>>

ProtectHead(p) ==
    /\ p \in Proc
    /\ phase[p] = "popProtectHead"
    /\ phase' = SetAt(phase, p, "popValidateHead")
    /\ savedHead' = SetAt(savedHead, p, head)
    /\ savedHeadGen' = SetAt(savedHeadGen, p, generation[head])
    /\ hazardPrimary' = SetAt(hazardPrimary, p, head)
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            hazardNext, savedTail, savedTailGen, savedNext, savedNextGen,
            newNode, pendingValue, result, retired, scanCandidates, scanRemaining,
            scanSeen, pushes, pops, contents>>

ValidateHead(p) ==
    /\ p \in Proc
    /\ phase[p] = "popValidateHead"
    /\ IF HeadValid(p)
          THEN /\ phase' = SetAt(phase, p, "popReadNext")
               /\ UNCHANGED hazardPrimary
          ELSE /\ phase' = SetAt(phase, p, "popProtectHead")
               /\ hazardPrimary' = SetAt(hazardPrimary, p, None)
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            hazardNext, savedHead, savedHeadGen, savedTail, savedTailGen,
            savedNext, savedNextGen, newNode, pendingValue, result,
            retired, scanCandidates, scanRemaining, scanSeen, pushes, pops, contents>>

ReadHeadNext(p) ==
    /\ p \in Proc
    /\ phase[p] = "popReadNext"
    /\ HeadProtected(p)
    /\ phase' = SetAt(phase, p, "popProtectNext")
    /\ savedNext' = SetAt(savedNext, p, next[savedHead[p]])
    /\ savedNextGen' =
          SetAt(savedNextGen, p,
                IF next[savedHead[p]] = None
                   THEN 0
                   ELSE generation[next[savedHead[p]]])
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            hazardPrimary, hazardNext, savedHead, savedHeadGen,
            savedTail, savedTailGen, newNode, pendingValue, result,
            retired, scanCandidates, scanRemaining, scanSeen, pushes, pops, contents>>

ProtectNext(p) ==
    /\ p \in Proc
    /\ phase[p] = "popProtectNext"
    /\ phase' = SetAt(phase, p, "popValidateNext")
    /\ hazardNext' = SetAt(hazardNext, p, savedNext[p])
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            hazardPrimary, savedHead, savedHeadGen, savedTail,
            savedTailGen, savedNext, savedNextGen, newNode,
            pendingValue, result, retired, scanCandidates, scanRemaining, scanSeen,
            pushes, pops, contents>>

ValidateNext(p) ==
    /\ p \in Proc
    /\ phase[p] = "popValidateNext"
    /\ IF NextValid(p)
          THEN /\ phase' = SetAt(phase, p, "popReadTail")
               /\ UNCHANGED <<hazardPrimary, hazardNext>>
          ELSE /\ phase' = SetAt(phase, p, "popProtectHead")
               /\ hazardPrimary' = SetAt(hazardPrimary, p, None)
               /\ hazardNext' = SetAt(hazardNext, p, None)
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            savedHead, savedHeadGen, savedTail, savedTailGen,
            savedNext, savedNextGen, newNode, pendingValue, result,
            retired, scanCandidates, scanRemaining, scanSeen, pushes, pops, contents>>

ReadTail(p) ==
    /\ p \in Proc
    /\ phase[p] = "popReadTail"
    /\ NextProtected(p)
    /\ phase' = SetAt(phase, p, "popCAS")
    /\ savedTail' = SetAt(savedTail, p, tail)
    /\ savedTailGen' = SetAt(savedTailGen, p, generation[tail])
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            hazardPrimary, hazardNext, savedHead, savedHeadGen,
            savedNext, savedNextGen, newNode, pendingValue, result,
            retired, scanCandidates, scanRemaining, scanSeen, pushes, pops, contents>>

PopCAS(p) ==
    /\ p \in Proc
    /\ phase[p] = "popCAS"
    /\ IF ~NextValid(p) \/ tail # savedTail[p]
          THEN /\ phase' = SetAt(phase, p, "popProtectHead")
               /\ hazardPrimary' = SetAt(hazardPrimary, p, None)
               /\ hazardNext' = SetAt(hazardNext, p, None)
               /\ UNCHANGED <<head, tail, chain, result, contents>>
          ELSE IF savedNext[p] = None
            THEN /\ phase' = SetAt(phase, p, "popEmpty")
                 /\ UNCHANGED
                       <<head, tail, chain, hazardPrimary, hazardNext,
                         result, contents>>
            ELSE IF savedHead[p] = tail
              THEN /\ tail' = savedNext[p]
                   /\ phase' = SetAt(phase, p, "popProtectHead")
                   /\ hazardPrimary' = SetAt(hazardPrimary, p, None)
                   /\ hazardNext' = SetAt(hazardNext, p, None)
                   /\ UNCHANGED <<head, chain, result, contents>>
              ELSE /\ Len(chain) >= 2
                   /\ savedNext[p] = chain[2]
                   /\ head' = savedNext[p]
                   /\ chain' = Tail(chain)
                   /\ contents' = Tail(contents)
                   /\ result' = SetAt(result, p, payload[savedNext[p]])
                   /\ phase' = SetAt(phase, p, "popRetire")
                   /\ UNCHANGED <<tail, hazardPrimary, hazardNext>>
    /\ UNCHANGED
          <<allocated, payload, next, generation,
            savedHead, savedHeadGen, savedTail, savedTailGen,
            savedNext, savedNextGen, newNode, pendingValue, retired,
            scanCandidates, scanRemaining, scanSeen, pushes, pops>>

FinishEmpty(p) ==
    /\ p \in Proc
    /\ phase[p] = "popEmpty"
    /\ phase' = SetAt(phase, p, "idle")
    /\ hazardPrimary' = SetAt(hazardPrimary, p, None)
    /\ hazardNext' = SetAt(hazardNext, p, None)
    /\ result' = SetAt(result, p, Empty)
    /\ pops' = SetAt(pops, p, pops[p] + 1)
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            savedHead, savedHeadGen, savedTail, savedTailGen,
            savedNext, savedNextGen, newNode, pendingValue, retired,
            scanCandidates, scanRemaining, scanSeen, pushes, contents>>

RetireHead(p) ==
    /\ p \in Proc
    /\ phase[p] = "popRetire"
    /\ savedHead[p] \in allocated \ QueueNodes
    /\ savedHead[p] # tail
    /\ phase' = SetAt(phase, p, "idle")
    /\ retired' = SetAt(retired, p, retired[p] \cup {savedHead[p]})
    /\ hazardPrimary' = SetAt(hazardPrimary, p, None)
    /\ hazardNext' = SetAt(hazardNext, p, None)
    /\ pops' = SetAt(pops, p, pops[p] + 1)
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            savedHead, savedHeadGen, savedTail, savedTailGen,
            savedNext, savedNextGen, newNode, pendingValue, result,
            scanCandidates, scanRemaining, scanSeen, pushes, contents>>

BeginScan(p) ==
    /\ p \in Proc
    /\ phase[p] = "idle"
    /\ retired[p] # {}
    /\ phase' = SetAt(phase, p, "scan")
    /\ scanCandidates' = SetAt(scanCandidates, p, retired[p])
    /\ scanRemaining' = SetAt(scanRemaining, p, Proc)
    /\ scanSeen' = SetAt(scanSeen, p, {})
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            hazardPrimary, hazardNext, savedHead, savedHeadGen,
            savedTail, savedTailGen, savedNext, savedNextGen,
            newNode, pendingValue, result, retired, pushes, pops,
            contents>>

ObserveHazards(p, q) ==
    /\ p \in Proc
    /\ q \in Proc
    /\ phase[p] = "scan"
    /\ q \in scanRemaining[p]
    /\ scanRemaining' =
          SetAt(scanRemaining, p, scanRemaining[p] \ {q})
    /\ scanSeen' =
          SetAt(scanSeen, p,
                scanSeen[p]
                  \cup ({hazardPrimary[q], hazardNext[q]} \ {None}))
    /\ UNCHANGED
          <<phase, head, tail, chain, allocated, payload, next,
            generation, hazardPrimary, hazardNext, savedHead,
            savedHeadGen, savedTail, savedTailGen, savedNext,
            savedNextGen, newNode, pendingValue, result, retired,
            scanCandidates, pushes, pops, contents>>

Reclaim(p, n) ==
    /\ p \in Proc
    /\ n \in Node
    /\ phase[p] = "scan"
    /\ scanRemaining[p] = {}
    /\ n \in scanCandidates[p] \ scanSeen[p]
    /\ allocated' = allocated \ {n}
    /\ retired' = SetAt(retired, p, retired[p] \ {n})
    /\ scanCandidates' =
          SetAt(scanCandidates, p, scanCandidates[p] \ {n})
    /\ payload' = SetAt(payload, n, None)
    /\ next' = SetAt(next, n, None)
    /\ UNCHANGED
          <<phase, head, tail, chain, generation,
            hazardPrimary, hazardNext, savedHead, savedHeadGen,
            savedTail, savedTailGen, savedNext, savedNextGen,
            newNode, pendingValue, result, scanRemaining, scanSeen,
            pushes, pops, contents>>

FinishScan(p) ==
    /\ p \in Proc
    /\ phase[p] = "scan"
    /\ scanRemaining[p] = {}
    /\ phase' = SetAt(phase, p, "idle")
    /\ scanCandidates' = SetAt(scanCandidates, p, {})
    /\ scanRemaining' = SetAt(scanRemaining, p, {})
    /\ scanSeen' = SetAt(scanSeen, p, {})
    /\ UNCHANGED
          <<head, tail, chain, allocated, payload, next, generation,
            hazardPrimary, hazardNext, savedHead, savedHeadGen,
            savedTail, savedTailGen, savedNext, savedNextGen,
            newNode, pendingValue, result, retired, pushes, pops,
            contents>>

Next ==
    \/ \E p \in Proc, value \in Value : BeginPush(p, value)
    \/ \E p \in Proc : ProtectTail(p)
    \/ \E p \in Proc : ValidateTail(p)
    \/ \E p \in Proc : ReadTailNext(p)
    \/ \E p \in Proc : PushCAS(p)
    \/ \E p \in Proc : FinishPush(p)
    \/ \E p \in Proc : BeginPop(p)
    \/ \E p \in Proc : ProtectHead(p)
    \/ \E p \in Proc : ValidateHead(p)
    \/ \E p \in Proc : ReadHeadNext(p)
    \/ \E p \in Proc : ProtectNext(p)
    \/ \E p \in Proc : ValidateNext(p)
    \/ \E p \in Proc : ReadTail(p)
    \/ \E p \in Proc : PopCAS(p)
    \/ \E p \in Proc : FinishEmpty(p)
    \/ \E p \in Proc : RetireHead(p)
    \/ \E p \in Proc : BeginScan(p)
    \/ \E p, q \in Proc : ObserveHazards(p, q)
    \/ \E p \in Proc, n \in Node : Reclaim(p, n)
    \/ \E p \in Proc : FinishScan(p)

Program(p) ==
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
    \/ \E q \in Proc : ObserveHazards(p, q)
    \/ \E n \in Node : Reclaim(p, n)
    \/ FinishScan(p)

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ \A p \in Proc : WF_vars(Program(p))

Liveness ==
    \A p \in Proc : [](phase[p] # "idle" => <>(phase[p] = "idle"))

=============================================================================
