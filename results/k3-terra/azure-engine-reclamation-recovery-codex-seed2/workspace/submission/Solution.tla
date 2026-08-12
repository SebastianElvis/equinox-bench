------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Key, LBA, Reader, MaxTxn, MaxSnapshots, NONE

VARIABLES V7, V1, V8, V6, V5, V3, V2, V9, V4

vars == <<V7, V1, V8, V6, V5, V3, V2, V9, V4>>

RootType == [Key -> (LBA \cup {NONE})]

ReaderRecordType ==
    [reader : Reader,
     txn    : 1..MaxTxn,
     root   : RootType]

RootAddresses(root) ==
    {lba \in LBA : \E k \in Key : root[k] = lba}

CurrentRootAddresses == RootAddresses(V7)

ViewAddresses(rec) == RootAddresses(rec.root)

ReaderIds(records) == {rec.reader : rec \in records}

LiveReaders == V6 \cup V8

PinCount(lba) ==
    Cardinality({rec \in LiveReaders : lba \in ViewAddresses(rec)})

Collectable == {lba \in V5 : PinCount(lba) = 0}

NoAliases(root) ==
    \A k1 \in Key, k2 \in Key :
        /\ k1 # k2
        /\ root[k1] # NONE
        /\ root[k2] # NONE
        => root[k1] # root[k2]

MakeReaderRecord(r) ==
    [reader |-> r, txn |-> V1, root |-> V7]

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
    \E lba \in V2 :
        LET old == V7[k] IN
        /\ V1 < MaxTxn
        /\ V7' = [V7 EXCEPT ![k] = lba]
        /\ V1' = V1 + 1
        /\ V8' = V8
        /\ V6' = V6
        /\ V5' = IF old = NONE \/ PinCount(old) = 0
                  THEN V5
                  ELSE V5 \cup {old}
        /\ V3' = IF old = NONE \/ PinCount(old) > 0
                  THEN V3 \cup {lba}
                  ELSE (V3 \ {old}) \cup {lba}
        /\ V2' = IF old = NONE \/ PinCount(old) > 0
                  THEN V2 \ {lba}
                  ELSE (V2 \cup {old}) \ {lba}
        /\ V9' = V9
        /\ V4' = FALSE

A2 ==
    /\ Collectable # {}
    /\ V7' = V7
    /\ V1' = V1
    /\ V8' = V8
    /\ V6' = V6
    /\ V5' = V5 \ Collectable
    /\ V3' = V3 \ Collectable
    /\ V2' = V2 \cup Collectable
    /\ V9' = V9
    /\ V4' = FALSE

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

A4(k) ==
    LET old == V7[k] IN
    /\ old # NONE
    /\ V1 < MaxTxn
    /\ PinCount(old) = 0
    /\ V7' = [V7 EXCEPT ![k] = NONE]
    /\ V1' = V1 + 1
    /\ V8' = V8
    /\ V6' = V6
    /\ V5' = V5
    /\ V3' = V3 \ {old}
    /\ V2' = V2 \cup {old}
    /\ V9' = V9
    /\ V4' = FALSE

A1 ==
    \E r \in Reader \ ReaderIds(LiveReaders) :
        /\ Cardinality(LiveReaders) < MaxSnapshots
        /\ V7' = V7
        /\ V1' = V1
        /\ V8' = V8
        /\ V6' = V6 \cup {MakeReaderRecord(r)}
        /\ V5' = V5
        /\ V3' = V3
        /\ V2' = V2
        /\ V9' = V9
        /\ V4' = FALSE

A5 ==
    \E rec \in V6 :
        /\ V7' = V7
        /\ V1' = V1
        /\ V8' = V8 \cup {rec}
        /\ V6' = V6 \ {rec}
        /\ V5' = V5
        /\ V3' = V3
        /\ V2' = V2
        /\ V9' = V9
        /\ V4' = FALSE

A3 ==
    \E rec \in V8 :
        /\ V7' = V7
        /\ V1' = V1
        /\ V8' = V8 \ {rec}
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
    /\ V3' = CurrentRootAddresses
    /\ V2' = LBA \ CurrentRootAddresses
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

TypeOK ==
    /\ V7 \in RootType
    /\ V1 \in 1..MaxTxn
    /\ V8 \subseteq ReaderRecordType
    /\ V6 \subseteq ReaderRecordType
    /\ V5 \subseteq LBA
    /\ V3 \subseteq LBA
    /\ V2 \subseteq LBA
    /\ V9 \subseteq LBA
    /\ V4 \in BOOLEAN

O1 ==
    /\ V8 \cap V6 = {}
    /\ ReaderIds(V8) \cap ReaderIds(V6) = {}

O2 ==
    /\ Cardinality(ReaderIds(LiveReaders)) = Cardinality(LiveReaders)
    /\ Cardinality(LiveReaders) \leq MaxSnapshots

O3 ==
    /\ CurrentRootAddresses \subseteq V3
    /\ CurrentRootAddresses \cap V5 = {}

O4 ==
    /\ V3 \cap V2 = {}
    /\ V3 \cup V2 = LBA

O5 == V5 \subseteq (V3 \ CurrentRootAddresses)

O6 ==
    \A rec \in LiveReaders :
        rec.txn \leq V1

O7 == \A rec \in LiveReaders : ViewAddresses(rec) \subseteq V3

O8(lba) == lba \in V2 => PinCount(lba) = 0

O9(r) ==
    Cardinality({rec \in LiveReaders : rec.reader = r}) \leq 1

O10 ==
    V4 =>
        /\ V3 = CurrentRootAddresses
        /\ V2 = LBA \ CurrentRootAddresses

O11 ==
    V4 =>
        /\ V8 = {}
        /\ V6 = {}
        /\ V5 = {}
        /\ V9 = {}

O12 == NoAliases(V7)

O13 == \A rec \in LiveReaders : NoAliases(rec.root)

O14 ==
    /\ V9 \subseteq V3
    /\ V9 \cap CurrentRootAddresses = {}
    /\ V9 \cap V5 = {}
    /\ V3 = CurrentRootAddresses \cup V5 \cup V9

=============================================================================
