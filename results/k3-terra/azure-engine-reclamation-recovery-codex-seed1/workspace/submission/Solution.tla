---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets

CONSTANTS Key, LBA, Reader, MaxTxn, MaxSnapshots, NONE

VARIABLES V7, V1, V8, V6, V5, V3, V2, V9, V4

vars == <<V7, V1, V8, V6, V5, V3, V2, V9, V4>>

RootType == [Key -> (LBA \cup {NONE})]

EmptyRoot == [k \in Key |-> NONE]

RootAddresses(root) ==
  {lba \in LBA : \E k \in Key : root[k] = lba}

RecordType ==
  [reader : Reader, txn : 1..MaxTxn, view : RootType]

Records == V6 \cup V8

ReaderIds(records) == {record.reader : record \in records}

VisibleAddresses(records) ==
  {lba \in LBA : \E record \in records : lba \in RootAddresses(record.view)}

PinCount(lba) ==
  Cardinality({record \in Records : lba \in RootAddresses(record.view)})

Reclaimable == {lba \in V5 : PinCount(lba) = 0}

ReleaseSet(lba) == IF lba = NONE THEN {} ELSE {lba}

Init ==
  /\ V7 = EmptyRoot
  /\ V1 = 1
  /\ V8 = {}
  /\ V6 = {}
  /\ V5 = {}
  /\ V3 = {}
  /\ V2 = LBA
  /\ V9 = {}
  /\ V4 = FALSE

\* A successful write allocates a free page and publishes one new root entry.
A7(k) ==
  /\ k \in Key
  /\ V1 < MaxTxn
  /\ \E lba \in V2 :
       LET old == V7[k] IN
         /\ V7' = [V7 EXCEPT ![k] = lba]
         /\ V1' = V1 + 1
         /\ V8' = V8
         /\ V6' = V6
         /\ V9' = V9
         /\ V5' =
              IF old = NONE \/ PinCount(old) = 0
              THEN V5
              ELSE V5 \cup {old}
         /\ V3' =
              IF old = NONE \/ PinCount(old) = 0
              THEN (V3 \cup {lba}) \ ReleaseSet(old)
              ELSE V3 \cup {lba}
         /\ V2' =
              IF old = NONE \/ PinCount(old) = 0
              THEN (V2 \ {lba}) \cup ReleaseSet(old)
              ELSE V2 \ {lba}
         /\ V4' = FALSE

\* Reclaim every retired page for which no reader still has a pin.
A2 ==
  /\ Reclaimable # {}
  /\ V7' = V7
  /\ V1' = V1
  /\ V8' = V8
  /\ V6' = V6
  /\ V5' = V5 \ Reclaimable
  /\ V3' = V3 \ Reclaimable
  /\ V2' = V2 \cup Reclaimable
  /\ V9' = V9
  /\ V4' = FALSE

\* A failed write reserves an otherwise free page.
A8 ==
  \E lba \in V2 :
    /\ V7' = V7
    /\ V1' = V1
    /\ V8' = V8
    /\ V6' = V6
    /\ V5' = V5
    /\ V3' = V3 \cup {lba}
    /\ V2' = V2 \ {lba}
    /\ V9' = V9 \cup {lba}
    /\ V4' = FALSE

\* Return one page that a failed write reserved.
A9 ==
  \E lba \in V9 :
    /\ V7' = V7
    /\ V1' = V1
    /\ V8' = V8
    /\ V6' = V6
    /\ V5' = V5
    /\ V3' = V3 \ {lba}
    /\ V2' = V2 \cup {lba}
    /\ V9' = V9 \ {lba}
    /\ V4' = FALSE

\* Delete a root entry only after its visible page has no pin.
A4(k) ==
  /\ k \in Key
  /\ V1 < MaxTxn
  /\ V7[k] # NONE
  /\ PinCount(V7[k]) = 0
  /\ V7' = [V7 EXCEPT ![k] = NONE]
  /\ V1' = V1 + 1
  /\ V8' = V8
  /\ V6' = V6
  /\ V5' = V5
  /\ V3' = V3 \ {V7[k]}
  /\ V2' = V2 \cup {V7[k]}
  /\ V9' = V9
  /\ V4' = FALSE

\* A registering reader first records its pin and its captured view.
A1 ==
  /\ Cardinality(Records) < MaxSnapshots
  /\ \E r \in Reader \ ReaderIds(Records) :
       LET record == [reader |-> r, txn |-> V1, view |-> V7] IN
         /\ V7' = V7
         /\ V1' = V1
         /\ V8' = V8
         /\ V6' = V6 \cup {record}
         /\ V5' = V5
         /\ V3' = V3
         /\ V2' = V2
         /\ V9' = V9
         /\ V4' = FALSE

\* Publication does not change the captured reader record.
A5 ==
  \E record \in V6 :
    /\ V7' = V7
    /\ V1' = V1
    /\ V8' = V8 \cup {record}
    /\ V6' = V6 \ {record}
    /\ V5' = V5
    /\ V3' = V3
    /\ V2' = V2
    /\ V9' = V9
    /\ V4' = FALSE

\* Reader removal only removes the published record.
A3 ==
  \E record \in V8 :
    /\ V7' = V7
    /\ V1' = V1
    /\ V8' = V8 \ {record}
    /\ V6' = V6
    /\ V5' = V5
    /\ V3' = V3
    /\ V2' = V2
    /\ V9' = V9
    /\ V4' = FALSE

\* Recovery discards volatile state and rebuilds the allocation bitmap.
A6 ==
  /\ V7' = V7
  /\ V1' = V1
  /\ V8' = {}
  /\ V6' = {}
  /\ V5' = {}
  /\ V3' = RootAddresses(V7)
  /\ V2' = LBA \ RootAddresses(V7)
  /\ V9' = {}
  /\ V4' = TRUE

Next ==
  \/ (\E k \in Key : A7(k))
  \/ A2
  \/ A8
  \/ A9
  \/ (\E k \in Key : A4(k))
  \/ A1
  \/ A5
  \/ A3
  \/ A6

Spec == Init /\ [][Next]_vars

\* A reader cannot be registering and published at the same time.
O1 == V6 \cap V8 = {}

\* The total number of live reader records respects the snapshot limit.
O2 == Cardinality(Records) <= MaxSnapshots

\* Every current root page is allocated and is not retired.
O3 ==
  \A k \in Key :
    (V7[k] # NONE) =>
      /\ V7[k] \in V3
      /\ V7[k] \notin V5

\* The allocator sets are a disjoint partition of all addresses.
O4 ==
  /\ V3 \cap V2 = {}
  /\ V3 \cup V2 = LBA

\* Retired pages remain allocated until reclamation.
O5 == V5 \subseteq V3

\* Failed-write reservations remain allocated until they are returned.
O6 == V9 \subseteq V3

\* This is the per-address form of reader protection.
O8(lba) ==
  (\E record \in Records : lba \in RootAddresses(record.view)) => lba \in V3

\* Every page visible from a registering or published reader stays allocated.
O7 == \A lba \in LBA : O8(lba)

\* A reader identity occurs in at most one live reader record.
O9(r) ==
  Cardinality({record \in Records : record.reader = r}) <= 1

\* The allocator bitmap immediately after recovery is exact.
O10 ==
  V4 =>
    /\ V3 = RootAddresses(V7)
    /\ V2 = LBA \ RootAddresses(V7)

\* This operator is the complete state type check.
O11 ==
  /\ V7 \in RootType
  /\ V1 \in 1..MaxTxn
  /\ V8 \subseteq RecordType
  /\ V6 \subseteq RecordType
  /\ V5 \subseteq LBA
  /\ V3 \subseteq LBA
  /\ V2 \subseteq LBA
  /\ V9 \subseteq LBA
  /\ V4 \in BOOLEAN

\* A captured transaction cannot be newer than the current transaction.
O12 ==
  \A record \in Records : record.txn <= V1

\* Two current root entries never share an allocated page.
O13 ==
  \A k1 \in Key :
    \A k2 \in Key :
      (k1 # k2 /\ V7[k1] # NONE /\ V7[k2] # NONE) => V7[k1] # V7[k2]

\* A failed reservation is neither committed nor pending reclamation.
O14 ==
  V9 \cap (RootAddresses(V7) \cup V5) = {}

=================================================
