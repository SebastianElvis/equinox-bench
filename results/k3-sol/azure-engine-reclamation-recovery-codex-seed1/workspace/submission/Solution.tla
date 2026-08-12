------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets

CONSTANTS Key, LBA, Reader, MaxTxn, MaxSnapshots, NONE

VARIABLES V7, V1, V8, V6, V5, V3, V2, V9, V4

LOCAL StateVars == <<V7, V1, V8, V6, V5, V3, V2, V9, V4>>

LOCAL RootAddresses(root) == {root[k] : k \in Key} \ {NONE}

LOCAL ReaderRecordType ==
    [reader : Reader,
     txn    : 1..MaxTxn,
     root   : [Key -> LBA \cup {NONE}]]

ASSUME /\ IsFiniteSet(Key)
       /\ IsFiniteSet(LBA)
       /\ IsFiniteSet(Reader)
       /\ NONE \notin LBA
       /\ MaxTxn \in Nat \ {0}
       /\ MaxSnapshots \in Nat

\* These operators expose the derived parts of the model.
O2 == RootAddresses(V7)

O5 == V6 \cup V8

O9(r) == RootAddresses(r.root)

O6 == UNION {O9(r) : r \in O5}

O8(lba) == Cardinality({r \in O5 : lba \in O9(r)})

O12 == {r.reader : r \in O5}

O13 == {lba \in V5 : O8(lba) = 0}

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

\* Register a reader. The registering record contributes its pins at once.
A1 ==
    /\ Cardinality(O5) < MaxSnapshots
    /\ \E rid \in Reader \ O12:
          LET rec == [reader |-> rid, txn |-> V1, root |-> V7]
          IN  /\ V6' = V6 \cup {rec}
              /\ UNCHANGED <<V7, V1, V8, V5, V3, V2, V9>>
              /\ V4' = FALSE

\* Reclaim every pending address that has no current pin.
A2 ==
    /\ O13 # {}
    /\ V5' = V5 \ O13
    /\ V3' = V3 \ O13
    /\ V2' = V2 \cup O13
    /\ UNCHANGED <<V7, V1, V8, V6, V9>>
    /\ V4' = FALSE

\* Remove one published reader. Reclamation remains a separate action.
A3 ==
    \E rec \in V8:
        /\ V8' = V8 \ {rec}
        /\ UNCHANGED <<V7, V1, V6, V5, V3, V2, V9>>
        /\ V4' = FALSE

\* Delete one unpinned current mapping.
A4(k) ==
    /\ k \in Key
    /\ V1 < MaxTxn
    /\ V7[k] # NONE
    /\ O8(V7[k]) = 0
    /\ LET old == V7[k]
       IN  /\ V7' = [V7 EXCEPT ![k] = NONE]
           /\ V1' = V1 + 1
           /\ V3' = V3 \ {old}
           /\ V2' = V2 \cup {old}
           /\ UNCHANGED <<V8, V6, V5, V9>>
           /\ V4' = FALSE

\* Publish one reader that already owns all of its pins.
A5 ==
    \E rec \in V6:
        /\ V6' = V6 \ {rec}
        /\ V8' = V8 \cup {rec}
        /\ UNCHANGED <<V7, V1, V5, V3, V2, V9>>
        /\ V4' = FALSE

\* Recover from a crash and rebuild the volatile allocator state.
A6 ==
    /\ V8' = {}
    /\ V6' = {}
    /\ V5' = {}
    /\ V3' = O2
    /\ V2' = LBA \ O2
    /\ V9' = {}
    /\ V4' = TRUE
    /\ UNCHANGED <<V7, V1>>

\* Allocate and commit a replacement page for one key.
A7(k) ==
    /\ k \in Key
    /\ V1 < MaxTxn
    /\ \E fresh \in V2:
          LET old == V7[k]
              release ==
                  IF old # NONE /\ O8(old) = 0 THEN {old} ELSE {}
              defer ==
                  IF old # NONE /\ O8(old) > 0 THEN {old} ELSE {}
          IN  /\ V7' = [V7 EXCEPT ![k] = fresh]
              /\ V1' = V1 + 1
              /\ V5' = V5 \cup defer
              /\ V3' = (V3 \ release) \cup {fresh}
              /\ V2' = (V2 \ {fresh}) \cup release
              /\ UNCHANGED <<V8, V6, V9>>
              /\ V4' = FALSE

\* Reserve a page for a write that does not publish a root.
A8 ==
    \E fresh \in V2:
        /\ V9' = V9 \cup {fresh}
        /\ V3' = V3 \cup {fresh}
        /\ V2' = V2 \ {fresh}
        /\ UNCHANGED <<V7, V1, V8, V6, V5>>
        /\ V4' = FALSE

\* Return one page from a failed write.
A9 ==
    \E reserved \in V9:
        /\ V9' = V9 \ {reserved}
        /\ V3' = V3 \ {reserved}
        /\ V2' = V2 \cup {reserved}
        /\ UNCHANGED <<V7, V1, V8, V6, V5>>
        /\ V4' = FALSE

Next ==
    \/ A1
    \/ A2
    \/ A3
    \/ (\E k \in Key : A4(k))
    \/ A5
    \/ A6
    \/ (\E k \in Key : A7(k))
    \/ A8
    \/ A9

Spec == Init /\ [][Next]_StateVars

\* A reader identity occurs in at most one live reader record. A published
\* record still has every pin that it established before publication.
O1 ==
    /\ \A left, right \in O5:
          left.reader = right.reader => left = right
    /\ Cardinality(O5) <= MaxSnapshots
    /\ \A r \in O5 : r.txn <= V1
    /\ \A r \in V8 : \A lba \in O9(r) : O8(lba) > 0

\* Every current root page is allocated and is not pending reclamation.
O3 == O2 \subseteq (V3 \ V5)

\* The allocated and free address sets form an exact partition.
O4 == /\ V3 \cap V2 = {}
      /\ V3 \cup V2 = LBA

\* Every page in a captured reader view remains allocated.
O7 == O6 \subseteq V3

\* A recovery state has the exact allocator bitmap for the committed root.
O10 == V4 => /\ V3 = O2
             /\ V2 = LBA \ O2

\* This operator is the state type invariant.
O11 ==
    /\ V7 \in [Key -> LBA \cup {NONE}]
    /\ V1 \in 1..MaxTxn
    /\ V8 \subseteq ReaderRecordType
    /\ V6 \subseteq ReaderRecordType
    /\ V5 \subseteq LBA
    /\ V3 \subseteq LBA
    /\ V2 \subseteq LBA
    /\ V9 \subseteq LBA
    /\ V4 \in BOOLEAN

\* Failed-write reservations are neither committed nor pending pages.
O14 == /\ V9 \subseteq V3
       /\ V9 \cap (O2 \cup V5) = {}

=============================================================================
