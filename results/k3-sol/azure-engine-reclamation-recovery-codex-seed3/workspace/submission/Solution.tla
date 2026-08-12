------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Key, LBA, Reader, MaxTxn, MaxSnapshots, NONE

VARIABLES V7, V1, V8, V6, V5, V3, V2, V9, V4

LOCAL vars == <<V7, V1, V8, V6, V5, V3, V2, V9, V4>>

LOCAL RootLBAs(root) == {root[k] : k \in Key} \ {NONE}

LOCAL SnapshotLBAs(rec) == {rec.view[k] : k \in Key} \ {NONE}

LOCAL ReaderRecord ==
    [reader : Reader,
     txn    : 1..MaxTxn,
     view   : [Key -> LBA \cup {NONE}]]

LOCAL ReaderIdInUse(r) ==
    \E rec \in V6 \cup V8 : rec.reader = r

O9(r) ==
    SnapshotLBAs(r)

O8(lba) ==
    Cardinality({rec \in V6 \cup V8 : lba \in O9(rec)})

O1 ==
    /\ V6 \cap V8 = {}
    /\ \A rec \in V8 :
          /\ rec.txn <= V1
          /\ \A lba \in SnapshotLBAs(rec) : O8(lba) > 0

O2 ==
    /\ IsFiniteSet(Key)
    /\ IsFiniteSet(LBA)
    /\ IsFiniteSet(Reader)
    /\ NONE \notin LBA
    /\ MaxTxn \in Nat
    /\ MaxTxn >= 1
    /\ MaxSnapshots \in Nat
    /\ V7 \in [Key -> LBA \cup {NONE}]
    /\ V1 \in 1..MaxTxn
    /\ V8 \subseteq ReaderRecord
    /\ V6 \subseteq ReaderRecord
    /\ V5 \subseteq LBA
    /\ V3 \subseteq LBA
    /\ V2 \subseteq LBA
    /\ V9 \subseteq LBA
    /\ V4 \in BOOLEAN

O3 ==
    /\ RootLBAs(V7) \subseteq V3
    /\ RootLBAs(V7) \cap V5 = {}

O4 ==
    /\ V3 \cap V2 = {}
    /\ V3 \cup V2 = LBA

O5 ==
    /\ V5 \subseteq V3
    /\ V5 \cap RootLBAs(V7) = {}

O6 ==
    /\ V9 \subseteq V3
    /\ \A k1, k2 \in Key :
          (V7[k1] # NONE /\ V7[k1] = V7[k2]) => k1 = k2

O7 ==
    \A rec \in V6 \cup V8 : SnapshotLBAs(rec) \subseteq V3

O10 ==
    V4 =>
        /\ V3 = RootLBAs(V7)
        /\ V2 = LBA \ RootLBAs(V7)
        /\ V8 = {}
        /\ V6 = {}
        /\ V5 = {}
        /\ V9 = {}

O12 ==
    /\ Cardinality(V6 \cup V8) <= MaxSnapshots
    /\ \A rec1, rec2 \in V6 \cup V8 :
          rec1.reader = rec2.reader => rec1 = rec2

O13 ==
    \A rec \in V6 \cup V8 :
        /\ rec.txn <= V1
        /\ SnapshotLBAs(rec) \subseteq RootLBAs(V7) \cup V5

O14 ==
    /\ V9 \cap RootLBAs(V7) = {}
    /\ V9 \cap V5 = {}

O11 ==
    /\ O1
    /\ O2
    /\ O3
    /\ O4
    /\ O5
    /\ O6
    /\ O7
    /\ O10
    /\ O12
    /\ O13
    /\ O14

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
    /\ \E fresh \in V2 :
          LET old == V7[k]
              release ==
                  IF old # NONE /\ O8(old) = 0 THEN {old} ELSE {}
              defer ==
                  IF old # NONE /\ O8(old) > 0 THEN {old} ELSE {}
          IN  /\ V7' = [V7 EXCEPT ![k] = fresh]
              /\ V1' = V1 + 1
              /\ V5' = V5 \cup defer
              /\ V3' = (V3 \cup {fresh}) \ release
              /\ V2' = (V2 \ {fresh}) \cup release
              /\ V4' = FALSE
              /\ UNCHANGED <<V8, V6, V9>>

A2 ==
    LET reclaimable == {lba \in V5 : O8(lba) = 0}
    IN  /\ reclaimable # {}
        /\ V5' = V5 \ reclaimable
        /\ V3' = V3 \ reclaimable
        /\ V2' = V2 \cup reclaimable
        /\ V4' = FALSE
        /\ UNCHANGED <<V7, V1, V8, V6, V9>>

A8 ==
    \E fresh \in V2 :
        /\ V3' = V3 \cup {fresh}
        /\ V2' = V2 \ {fresh}
        /\ V9' = V9 \cup {fresh}
        /\ V4' = FALSE
        /\ UNCHANGED <<V7, V1, V8, V6, V5>>

A9 ==
    \E failed \in V9 :
        /\ V3' = V3 \ {failed}
        /\ V2' = V2 \cup {failed}
        /\ V9' = V9 \ {failed}
        /\ V4' = FALSE
        /\ UNCHANGED <<V7, V1, V8, V6, V5>>

A4(k) ==
    /\ k \in Key
    /\ V1 < MaxTxn
    /\ V7[k] # NONE
    /\ O8(V7[k]) = 0
    /\ V7' = [V7 EXCEPT ![k] = NONE]
    /\ V1' = V1 + 1
    /\ V3' = V3 \ {V7[k]}
    /\ V2' = V2 \cup {V7[k]}
    /\ V4' = FALSE
    /\ UNCHANGED <<V8, V6, V5, V9>>

A1 ==
    /\ Cardinality(V6 \cup V8) < MaxSnapshots
    /\ \E r \in Reader :
          /\ ~ReaderIdInUse(r)
          /\ V6' = V6 \cup
                       {[reader |-> r, txn |-> V1, view |-> V7]}
          /\ V4' = FALSE
          /\ UNCHANGED <<V7, V1, V8, V5, V3, V2, V9>>

A5 ==
    \E rec \in V6 :
        /\ V6' = V6 \ {rec}
        /\ V8' = V8 \cup {rec}
        /\ V4' = FALSE
        /\ UNCHANGED <<V7, V1, V5, V3, V2, V9>>

A3 ==
    \E rec \in V8 :
        /\ V8' = V8 \ {rec}
        /\ V4' = FALSE
        /\ UNCHANGED <<V7, V1, V6, V5, V3, V2, V9>>

A6 ==
    /\ V8' = {}
    /\ V6' = {}
    /\ V5' = {}
    /\ V3' = RootLBAs(V7)
    /\ V2' = LBA \ RootLBAs(V7)
    /\ V9' = {}
    /\ V4' = TRUE
    /\ UNCHANGED <<V7, V1>>

Next ==
    \/ \E k \in Key : A7(k)
    \/ A2
    \/ A8
    \/ A9
    \/ \E k \in Key : A4(k)
    \/ A1
    \/ A5
    \/ A3
    \/ A6

Spec == Init /\ [][Next]_vars

=============================================================================
