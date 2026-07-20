------------------------------ MODULE Check ------------------------------
EXTENDS Solution

HiddenObs == <<queues, enqCount, deqCount, itemState, stamp, nextStamp,
               dequeueOrder, rankAtRemoval, mode, cursor, versionSnapshot,
               emptyReturns>>
HiddenQueue == 0..(QueueCount - 1)
HiddenItem == 1..MaxItem

HiddenInSeq(s, x) == \E i \in 1..Len(s) : s[i] = x
HiddenOccurrences(x) ==
    Cardinality({
        loc \in HiddenQueue \X (1..MaxItem) :
            loc[2] <= Len(queues[loc[1]])
            /\ queues[loc[1]][loc[2]] = x
    })
HiddenOlderAfter(x, y) ==
    \E i, j \in 1..Len(dequeueOrder) :
        /\ i < j
        /\ dequeueOrder[i] = x
        /\ dequeueOrder[j] = y
HiddenExpectedRank(x) ==
    Cardinality({
        y \in HiddenItem :
            stamp[y] < stamp[x]
            /\ (itemState[y] = "queued" \/ HiddenOlderAfter(x, y))
    })

HiddenSafety ==
    /\ TypeOK
    /\ nextStamp =
          1 + Cardinality({x \in HiddenItem : itemState[x] # "fresh"})
    /\ \A q \in HiddenQueue :
          /\ enqCount[q] = deqCount[q] + Len(queues[q])
          /\ \A i, j \in 1..Len(queues[q]) :
                i < j => stamp[queues[q][i]] < stamp[queues[q][j]]
    /\ \A x \in HiddenItem :
          /\ (itemState[x] = "queued") <=> (HiddenOccurrences(x) = 1)
          /\ (itemState[x] = "fresh") => (stamp[x] = 0)
          /\ (itemState[x] # "fresh") => (stamp[x] \in 1..MaxItem)
          /\ (itemState[x] = "removed") <=> HiddenInSeq(dequeueOrder, x)
          /\ (itemState[x] # "removed") => rankAtRemoval[x] = 0
          /\ (itemState[x] = "removed") =>
                rankAtRemoval[x] = HiddenExpectedRank(x)
    /\ \A x, y \in HiddenItem :
          (x # y /\ stamp[x] # 0 /\ stamp[y] # 0) =>
              stamp[x] # stamp[y]
    /\ \A i, j \in 1..Len(dequeueOrder) :
          i # j => dequeueOrder[i] # dequeueOrder[j]

QueuedExists == \E x \in HiddenItem : itemState[x] = "queued"
RemovedExists == \E x \in HiddenItem : itemState[x] = "removed"
PositiveRankExists ==
    \E x \in HiddenItem :
        itemState[x] = "removed" /\ rankAtRemoval[x] > 0
Collecting == mode = "collect"
Validating == mode = "validate"
RestartPending ==
    mode = "validate" /\ enqCount[cursor] # versionSnapshot[cursor]
EmptyReturned == emptyReturns > 0

NoQueued == ~QueuedExists
NoRemoved == ~RemovedExists
NoPositiveRank == ~PositiveRankExists
NeverCollecting == ~Collecting
NeverValidating == ~Validating
NeverRestartPending == ~RestartPending
NeverEmptyReturned == ~EmptyReturned

=============================================================================
