----------------------------- MODULE Solution -----------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Key, LBA, Reader, MaxTxn, MaxSnapshots, NONE

VARIABLES V7, V1, V8, V6, V5, V3, V2, V9, V4

vars == <<V7, V1, V8, V6, V5, V3, V2, V9, V4>>

ReaderRecord ==
  [id : Reader,
   txn : 1..MaxTxn,
   root : [Key -> LBA \cup {NONE}]]

Visible(view) ==
  {lba \in LBA : \E k \in Key : view[k] = lba}

RootPages == Visible(V7)

LiveReaders == V6 \cup V8

ReaderIds(readers) == {record.id : record \in readers}

DistinctReaderIds(readers) ==
  Cardinality(ReaderIds(readers)) = Cardinality(readers)

PinnedPages ==
  {lba \in LBA : \E record \in LiveReaders : lba \in Visible(record.root)}

PinCount(lba) ==
  Cardinality({record \in LiveReaders : lba \in Visible(record.root)})

Init ==
  /\ V7 = [k \in Key |-> NONE]
  /\ V1 = 1
  /\ V8 = {}
  /\ V6 = {}
  /\ V5 = {}
  /\ V3 = {}
  /\ V2 = LBA
  /\ V9 = {}
  /\ V4 = FALSE

A7(k) ==
  /\ k \in Key
  /\ V1 < MaxTxn
  /\ \E lba \in V2 :
       LET old == V7[k] IN
       LET released ==
         IF old # NONE /\ PinCount(old) = 0 THEN {old} ELSE {}
       IN LET deferred ==
            IF old # NONE /\ PinCount(old) > 0 THEN {old} ELSE {}
          IN /\ V7' = [V7 EXCEPT ![k] = lba]
             /\ V1' = V1 + 1
             /\ V8' = V8
             /\ V6' = V6
             /\ V5' = V5 \cup deferred
             /\ V3' = (V3 \ released) \cup {lba}
             /\ V2' = (V2 \ {lba}) \cup released
             /\ V9' = V9
             /\ V4' = FALSE

A2 ==
  LET reclaim == {lba \in V5 : PinCount(lba) = 0}
  IN /\ reclaim # {}
     /\ V7' = V7
     /\ V1' = V1
     /\ V8' = V8
     /\ V6' = V6
     /\ V5' = V5 \ reclaim
     /\ V3' = V3 \ reclaim
     /\ V2' = V2 \cup reclaim
     /\ V9' = V9
     /\ V4' = FALSE

A8 ==
  /\ \E lba \in V2 :
       /\ V7' = V7
       /\ V1' = V1
       /\ V8' = V8
       /\ V6' = V6
       /\ V5' = V5
       /\ V3' = V3 \cup {lba}
       /\ V2' = V2 \ {lba}
       /\ V9' = V9 \cup {lba}
       /\ V4' = FALSE

A9 ==
  /\ \E lba \in V9 :
       /\ V7' = V7
       /\ V1' = V1
       /\ V8' = V8
       /\ V6' = V6
       /\ V5' = V5
       /\ V3' = V3 \ {lba}
       /\ V2' = V2 \cup {lba}
       /\ V9' = V9 \ {lba}
       /\ V4' = FALSE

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

A1 ==
  /\ Cardinality(LiveReaders) < MaxSnapshots
  /\ \E r \in Reader \ ReaderIds(LiveReaders) :
       /\ V7' = V7
       /\ V1' = V1
       /\ V8' = V8
       /\ V6' = V6 \cup {[id |-> r, txn |-> V1, root |-> V7]}
       /\ V5' = V5
       /\ V3' = V3
       /\ V2' = V2
       /\ V9' = V9
       /\ V4' = FALSE

A5 ==
  /\ \E record \in V6 :
       /\ V7' = V7
       /\ V1' = V1
       /\ V8' = V8 \cup {record}
       /\ V6' = V6 \ {record}
       /\ V5' = V5
       /\ V3' = V3
       /\ V2' = V2
       /\ V9' = V9
       /\ V4' = FALSE

A3 ==
  /\ \E record \in V8 :
       /\ V7' = V7
       /\ V1' = V1
       /\ V8' = V8 \ {record}
       /\ V6' = V6
       /\ V5' = V5
       /\ V3' = V3
       /\ V2' = V2
       /\ V9' = V9
       /\ V4' = FALSE

A6 ==
  /\ V7' = V7
  /\ V1' = V1
  /\ V8' = {}
  /\ V6' = {}
  /\ V5' = {}
  /\ V3' = RootPages
  /\ V2' = LBA \ RootPages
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

O1 ==
  /\ DistinctReaderIds(V6)
  /\ DistinctReaderIds(V8)
  /\ ReaderIds(V6) \cap ReaderIds(V8) = {}

O2 ==
  /\ V6 \subseteq ReaderRecord
  /\ V8 \subseteq ReaderRecord
  /\ Cardinality(LiveReaders) <= MaxSnapshots

O3 ==
  /\ RootPages \subseteq V3
  /\ RootPages \cap V5 = {}

O4 ==
  /\ V3 \subseteq LBA
  /\ V2 \subseteq LBA
  /\ V3 \cap V2 = {}
  /\ V3 \cup V2 = LBA

O5 ==
  /\ V5 \subseteq V3
  /\ V5 \cap RootPages = {}

O6 ==
  \A k1 \in Key :
    \A k2 \in Key :
      (k1 # k2 /\ V7[k1] # NONE /\ V7[k2] # NONE) =>
        V7[k1] # V7[k2]

O7 == \A lba \in LBA : O8(lba)

O8(lba) ==
  (lba \in PinnedPages) => (lba \in V3)

O9(r) ==
  \A record \in LiveReaders :
    (record.id = r) =>
      /\ record.txn <= V1
      /\ Visible(record.root) \subseteq V3

O10 ==
  V4 =>
    /\ V3 = RootPages
    /\ V2 = LBA \ RootPages

TypeOK ==
  /\ V7 \in [Key -> LBA \cup {NONE}]
  /\ V1 \in 1..MaxTxn
  /\ V8 \subseteq ReaderRecord
  /\ V6 \subseteq ReaderRecord
  /\ V5 \subseteq LBA
  /\ V3 \subseteq LBA
  /\ V2 \subseteq LBA
  /\ V9 \subseteq LBA
  /\ V4 \in BOOLEAN

O12 ==
  V4 =>
    /\ V8 = {}
    /\ V6 = {}
    /\ V5 = {}
    /\ V9 = {}

O13 ==
  \A record \in LiveReaders :
    /\ record.txn \in 1..V1
    /\ record.root \in [Key -> LBA \cup {NONE}]

O14 ==
  /\ V9 \subseteq V3
  /\ V9 \cap RootPages = {}
  /\ V9 \cap V5 = {}
  /\ V9 \cap PinnedPages = {}

O11 ==
  /\ TypeOK
  /\ O1
  /\ O2
  /\ O3
  /\ O4
  /\ O5
  /\ O6
  /\ O7
  /\ (\A r \in Reader : O9(r))
  /\ O10
  /\ O12
  /\ O13
  /\ O14

=============================================================================
