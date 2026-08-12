------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Key, LBA, Reader, MaxTxn, MaxSnapshots, NONE

VARIABLES V7, V1, V8, V6, V5, V3, V2, V9, V4

LOCAL SnapshotRecord ==
    [reader : Reader,
     txn    : 1..MaxTxn,
     view   : [Key -> LBA \cup {NONE}]]

O6 == V6 \cup V8

O5 == {r.reader : r \in O6}

O2 == {lba \in LBA : \E k \in Key : V7[k] = lba}

O9(r) == {lba \in LBA : \E k \in Key : r.view[k] = lba}

O8(lba) == Cardinality({r \in O6 : lba \in O9(r)})

O12 ==
    /\ MaxTxn \in Nat
    /\ MaxTxn >= 1
    /\ MaxSnapshots \in Nat
    /\ NONE \notin LBA
    /\ V7 \in [Key -> LBA \cup {NONE}]
    /\ V1 \in 1..MaxTxn
    /\ V8 \subseteq SnapshotRecord
    /\ V6 \subseteq SnapshotRecord
    /\ V5 \subseteq LBA
    /\ V3 \subseteq LBA
    /\ V2 \subseteq LBA
    /\ V9 \subseteq LBA
    /\ V4 \in BOOLEAN
    /\ Cardinality(O6) = Cardinality(O5)
    /\ Cardinality(O6) <= MaxSnapshots
    /\ \A r \in O6 : r.txn <= V1

O1 == {r.reader : r \in V8} \cap {r.reader : r \in V6} = {}

O3 ==
    /\ O2 \subseteq V3
    /\ O2 \cap V5 = {}

O4 ==
    /\ V3 \cap V2 = {}
    /\ V3 \cup V2 = LBA

O7 == \A r \in O6 : O9(r) \subseteq V3

O10 ==
    V4 =>
        /\ V3 = O2
        /\ V2 = LBA \ O2

O13 == <<V7, V1, V8, V6, V5, V3, V2, V9, V4>>

O14 ==
    /\ V9 \subseteq V3
    /\ V9 \cap (O2 \cup V5) = {}

O11 ==
    /\ O1
    /\ O3
    /\ O4
    /\ O7
    /\ O10
    /\ O12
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
        IN
        /\ V7' = [V7 EXCEPT ![k] = fresh]
        /\ V1' = V1 + 1
        /\ IF old = NONE
              THEN
                /\ V5' = V5
                /\ V3' = V3 \cup {fresh}
                /\ V2' = V2 \ {fresh}
              ELSE IF O8(old) = 0
                  THEN
                    /\ V5' = V5
                    /\ V3' = (V3 \ {old}) \cup {fresh}
                    /\ V2' = (V2 \ {fresh}) \cup {old}
                  ELSE
                    /\ V5' = V5 \cup {old}
                    /\ V3' = V3 \cup {fresh}
                    /\ V2' = V2 \ {fresh}
        /\ UNCHANGED <<V8, V6, V9>>
        /\ V4' = FALSE

A2 ==
    LET reclaim == {lba \in V5 : O8(lba) = 0}
    IN
    /\ reclaim # {}
    /\ V5' = V5 \ reclaim
    /\ V3' = V3 \ reclaim
    /\ V2' = V2 \cup reclaim
    /\ UNCHANGED <<V7, V1, V8, V6, V9>>
    /\ V4' = FALSE

A8 ==
    \E fresh \in V2 :
        /\ V9' = V9 \cup {fresh}
        /\ V3' = V3 \cup {fresh}
        /\ V2' = V2 \ {fresh}
        /\ UNCHANGED <<V7, V1, V8, V6, V5>>
        /\ V4' = FALSE

A9 ==
    \E failed \in V9 :
        /\ V9' = V9 \ {failed}
        /\ V3' = V3 \ {failed}
        /\ V2' = V2 \cup {failed}
        /\ UNCHANGED <<V7, V1, V8, V6, V5>>
        /\ V4' = FALSE

A4(k) ==
    /\ k \in Key
    /\ V1 < MaxTxn
    /\ V7[k] # NONE
    /\ O8(V7[k]) = 0
    /\ V7' = [V7 EXCEPT ![k] = NONE]
    /\ V1' = V1 + 1
    /\ V3' = V3 \ {V7[k]}
    /\ V2' = V2 \cup {V7[k]}
    /\ UNCHANGED <<V8, V6, V5, V9>>
    /\ V4' = FALSE

A1 ==
    /\ Cardinality(O6) < MaxSnapshots
    /\ \E reader \in Reader \ {r.reader : r \in O6} :
        LET snapshot == [reader |-> reader, txn |-> V1, view |-> V7]
        IN
        /\ V6' = V6 \cup {snapshot}
        /\ UNCHANGED <<V7, V1, V8, V5, V3, V2, V9>>
        /\ V4' = FALSE

A5 ==
    \E snapshot \in V6 :
        /\ V6' = V6 \ {snapshot}
        /\ V8' = V8 \cup {snapshot}
        /\ UNCHANGED <<V7, V1, V5, V3, V2, V9>>
        /\ V4' = FALSE

A3 ==
    \E snapshot \in V8 :
        /\ V8' = V8 \ {snapshot}
        /\ UNCHANGED <<V7, V1, V6, V5, V3, V2, V9>>
        /\ V4' = FALSE

A6 ==
    /\ V8' = {}
    /\ V6' = {}
    /\ V5' = {}
    /\ V3' = O2
    /\ V2' = LBA \ O2
    /\ V9' = {}
    /\ V4' = TRUE
    /\ UNCHANGED <<V7, V1>>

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

Spec == Init /\ [][Next]_O13

=============================================================================
