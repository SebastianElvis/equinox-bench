------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS Vals, MaxKey, MaxNode, MaxOccupancy,
          READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT,
          ADD_TO_LEAF, SPLIT_LEAF, SPLIT_INNER,
          SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF,
          NIL, MISSING

O11 == 1..MaxKey
O18 == 1..MaxNode
O17 == NIL
O15 == MISSING

ASSUME /\ MaxKey \in Nat
       /\ MaxKey > 0
       /\ MaxNode \in Nat
       /\ MaxNode > 1
       /\ MaxOccupancy \in Nat
       /\ MaxOccupancy > 1
       /\ Vals # {}
       /\ O17 # O15
       /\ O17 \notin Vals
       /\ O15 \notin Vals
       /\ Cardinality({READY, GET_VALUE, FIND_LEAF_TO_ADD,
                        WHICH_TO_SPLIT, ADD_TO_LEAF, SPLIT_LEAF,
                        SPLIT_INNER, SPLIT_ROOT_LEAF,
                        SPLIT_ROOT_INNER, UPDATE_LEAF}) = 10
       /\ O17 \notin {READY, GET_VALUE, FIND_LEAF_TO_ADD,
                       WHICH_TO_SPLIT, ADD_TO_LEAF, SPLIT_LEAF,
                       SPLIT_INNER, SPLIT_ROOT_LEAF,
                       SPLIT_ROOT_INNER, UPDATE_LEAF}
       /\ O15 \notin {READY, GET_VALUE, FIND_LEAF_TO_ADD,
                       WHICH_TO_SPLIT, ADD_TO_LEAF, SPLIT_LEAF,
                       SPLIT_INNER, SPLIT_ROOT_LEAF,
                       SPLIT_ROOT_INNER, UPDATE_LEAF}

VARIABLES V9, V4, V5, V2, V6, V12,
          V3, V11, V7, V1, V8, V10

vars == <<V9, V4, V5, V2, V6, V12,
          V3, V11, V7, V1, V8, V10>>

\* O1 returns the parent. It returns O17 when no parent exists.
O1(node) ==
    LET parents ==
        {p \in O18 :
            V4[p] = "inner" /\
            (V6[p] = node \/
             \E key \in V5[p] : V2[p][key] = node)}
    IN IF parents = {}
       THEN O17
       ELSE CHOOSE p \in parents : TRUE

\* O2 applies the strict separator routing rule.
O2(node, key) ==
    LET greater == {separator \in V5[node] : key < separator}
    IN IF greater = {}
       THEN V6[node]
       ELSE LET least ==
                    CHOOSE separator \in greater :
                        \A other \in greater : separator <= other
            IN V2[node][least]

\* O8 identifies an unused leaf node.
O8(node) ==
    /\ node # V9
    /\ V4[node] = "leaf"
    /\ V5[node] = {}
    /\ O1(node) = O17

O3 == {node \in O18 : O8(node)}
O6 == {node \in O18 : V4[node] = "leaf"}

\* O9 returns the direct children of a node.
O9(node) ==
    IF V4[node] = "leaf"
    THEN {}
    ELSE {V2[node][key] : key \in V5[node]} \cup {V6[node]}

RECURSIVE O4(_, _)
O4(node, key) ==
    IF V4[node] = "leaf"
    THEN node
    ELSE O4(O2(node, key), key)

\* O16 returns the least item in a nonempty finite integer set.
O16(xs) ==
    CHOOSE item \in xs : \A other \in xs : item <= other

\* O20 returns the index of the lower median.
O20(n) == (n + 1) \div 2

\* O21 returns the lower median of a nonempty finite key set.
O21(keys) ==
    CHOOSE pivot \in keys :
        Cardinality({key \in keys : key <= pivot}) =
            O20(Cardinality(keys))

\* O19 returns all leaf keys below a node.
RECURSIVE O19(_)
O19(node) ==
    IF V4[node] = "leaf"
    THEN V5[node]
    ELSE UNION {O19(child) : child \in O9(node)}

\* O22 is the abstract key-value store.
O22 ==
    [key \in O11 |->
        LET owners ==
            {node \in O18 :
                V4[node] = "leaf" /\ key \in V5[node]}
        IN IF owners = {}
           THEN O15
           ELSE V12[CHOOSE node \in owners : TRUE][key]]

\* O23 checks all state domains.
O23 ==
    /\ V9 \in O18
    /\ V4 \in [O18 -> {"leaf", "inner"}]
    /\ V5 \in [O18 -> SUBSET O11]
    /\ V2 \in [O18 -> [O11 -> O18 \cup {O17}]]
    /\ V6 \in [O18 -> O18 \cup {O17}]
    /\ V12 \in [O18 -> [O11 -> Vals \cup {O15}]]
    /\ V3 \in O18 \cup {O17}
    /\ V11 \in Seq(O18)
    /\ Len(V11) <= MaxNode
    /\ V7 \in {READY, GET_VALUE, FIND_LEAF_TO_ADD,
                 WHICH_TO_SPLIT, ADD_TO_LEAF, SPLIT_LEAF,
                 SPLIT_INNER, SPLIT_ROOT_LEAF,
                 SPLIT_ROOT_INNER, UPDATE_LEAF}
    /\ V1 \in O11 \cup {O17}
    /\ V8 \in Vals \cup {O17}
    /\ V10 \in Vals \cup {O15, O17, "ok", "error"}

\* Every stored key has one value. All other value slots are absent.
O13 ==
    /\ \A node \in O18 : Cardinality(V5[node]) <= MaxOccupancy
    /\ \A node \in O18 :
        IF V4[node] = "leaf"
        THEN \A key \in O11 :
                 IF key \in V5[node]
                 THEN V12[node][key] \in Vals
                 ELSE V12[node][key] = O15
        ELSE \A key \in O11 : V12[node][key] = O15
    /\ LET Parents(node) ==
               {parent \in O18 :
                   V4[parent] = "inner" /\
                   (V6[parent] = node \/
                    \E key \in V5[parent] :
                        V2[parent][key] = node)}
       IN /\ Parents(V9) = {}
          /\ \A node \in O18 \ {V9} :
                 IF node \in O3
                 THEN Parents(node) = {}
                 ELSE Cardinality(Parents(node)) = 1
          /\ \A node \in O18 :
                 V4[node] = "inner" =>
                   Cardinality(O9(node)) = Cardinality(V5[node]) + 1

\* An inner node has all required child links.
O7 ==
    \A node \in O18 :
        V4[node] = "inner" =>
          /\ V6[node] \in O18
          /\ \A key \in V5[node] : V2[node][key] \in O18
          /\ \A key \in O11 \ V5[node] : V2[node][key] = O17

\* A leaf has no child link.
O10 ==
    \A node \in O18 :
        V4[node] = "leaf" =>
          /\ V6[node] = O17
          /\ \A key \in O11 : V2[node][key] = O17

\* No two leaves contain the same key.
O12 ==
    \A left, right \in O18 :
        (V4[left] = "leaf" /\ V4[right] = "leaf" /\ left # right)
        => V5[left] \cap V5[right] = {}

\* Each child stays inside the interval for its parent link.
O14 ==
    \A node \in O18 :
      V4[node] = "inner" =>
        /\ \A separator \in V5[node] :
             LET child == V2[node][separator]
             IN /\ \A key \in O19(child) : key < separator
                /\ \A lower \in V5[node] :
                       lower < separator =>
                         \A key \in O19(child) : lower <= key
        /\ \A key \in O19(V6[node]) :
             \A separator \in V5[node] : separator <= key

\* At least one unused node remains.
O5 == O3 # {}

Init ==
    /\ V9 \in O18
    /\ V4 = [node \in O18 |-> "leaf"]
    /\ V5 = [node \in O18 |-> {}]
    /\ V2 = [node \in O18 |-> [key \in O11 |-> O17]]
    /\ V6 = [node \in O18 |-> O17]
    /\ V12 = [node \in O18 |-> [key \in O11 |-> O15]]
    /\ V3 = O17
    /\ V11 = <<>>
    /\ V7 = READY
    /\ V1 = O17
    /\ V8 = O17
    /\ V10 = O17

A3(key) ==
    /\ V7 = READY
    /\ key \in O11
    /\ V7' = GET_VALUE
    /\ V1' = key
    /\ V8' = O17
    /\ V10' = O17
    /\ V3' = O17
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

A4 ==
    /\ V7 = GET_VALUE
    /\ LET leaf == O4(V9, V1)
       IN V10' = IF V1 \in V5[leaf]
                   THEN V12[leaf][V1]
                   ELSE O15
    /\ V7' = READY
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12,
                    V3, V11, V1, V8>>

A10(key, val) ==
    /\ V7 = READY
    /\ key \in O11
    /\ val \in Vals
    /\ V7' = UPDATE_LEAF
    /\ V1' = key
    /\ V8' = val
    /\ V10' = O17
    /\ V3' = O4(V9, key)
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

A9 ==
    /\ V7 = UPDATE_LEAF
    /\ IF V1 \in V5[V3]
       THEN /\ V12' = [V12 EXCEPT ![V3][V1] = V8]
            /\ V10' = "ok"
       ELSE /\ UNCHANGED V12
            /\ V10' = "error"
    /\ V7' = READY
    /\ UNCHANGED <<V9, V4, V5, V2, V6,
                    V3, V11, V1, V8>>

A5(key, val) ==
    /\ V7 = READY
    /\ key \in O11
    /\ val \in Vals
    /\ V7' = FIND_LEAF_TO_ADD
    /\ V1' = key
    /\ V8' = val
    /\ V10' = O17
    /\ V3' = O17
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

A2 ==
    /\ V7 = FIND_LEAF_TO_ADD
    /\ LET leaf == O4(V9, V1)
       IN /\ V3' = leaf
          /\ IF V1 \in V5[leaf] \/
                 Cardinality(V5[leaf]) < MaxOccupancy
             THEN /\ V7' = ADD_TO_LEAF
                  /\ V11' = <<>>
             ELSE /\ V7' = WHICH_TO_SPLIT
                  /\ V11' = <<leaf>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12,
                    V1, V8, V10>>

A11 ==
    /\ V7 = WHICH_TO_SPLIT
    /\ V11 # <<>>
    /\ LET current == V11[Len(V11)]
       IN IF current = V9
          THEN /\ V7' = IF V4[current] = "leaf"
                            THEN SPLIT_ROOT_LEAF
                            ELSE SPLIT_ROOT_INNER
               /\ V11' = V11
          ELSE LET parent == O1(current)
               IN /\ parent \in O18
                  /\ IF Cardinality(V5[parent]) = MaxOccupancy
                     THEN /\ V7' = WHICH_TO_SPLIT
                          /\ V11' = Append(V11, parent)
                     ELSE /\ V7' = IF V4[current] = "leaf"
                                         THEN SPLIT_LEAF
                                         ELSE SPLIT_INNER
                          /\ V11' = V11
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12,
                    V3, V1, V8, V10>>

A1 ==
    /\ V7 = ADD_TO_LEAF
    /\ V3 \in O18
    /\ V4[V3] = "leaf"
    /\ IF V1 \in V5[V3]
       THEN /\ UNCHANGED <<V5, V12>>
            /\ V10' = "error"
       ELSE /\ Cardinality(V5[V3]) < MaxOccupancy
            /\ V5' = [V5 EXCEPT ![V3] = @ \cup {V1}]
            /\ V12' = [V12 EXCEPT ![V3][V1] = V8]
            /\ V10' = "ok"
    /\ V7' = READY
    /\ UNCHANGED <<V9, V4, V2, V6, V3, V11, V1, V8>>

\* A6 splits a leaf below a nonfull parent.
A6 ==
    /\ V7 = SPLIT_LEAF
    /\ V11 # <<>>
    /\ V11[Len(V11)] = V3
    /\ V4[V3] = "leaf"
    /\ Cardinality(V5[V3]) = MaxOccupancy
    /\ V1 \notin V5[V3]
    /\ LET leaf == V3
           parent == O1(leaf)
           splitKeys == V5[leaf] \cup {V1}
           pivot == O21(splitKeys)
       IN /\ parent \in O18
          /\ V4[parent] = "inner"
          /\ Cardinality(V5[parent]) < MaxOccupancy
          /\ Cardinality(O3) >= 2
          /\ \E right \in O3 :
              LET parentMap ==
                    [key \in O11 |->
                        IF key = pivot
                        THEN leaf
                        ELSE IF V2[parent][key] = leaf
                             THEN right
                             ELSE V2[parent][key]]
              IN /\ V5' =
                       [V5 EXCEPT
                          ![leaf] = {key \in @ : key < pivot},
                          ![right] = {key \in V5[leaf] : pivot <= key},
                          ![parent] = @ \cup {pivot}]
                 /\ V2' = [V2 EXCEPT ![parent] = parentMap]
                 /\ V6' = IF V6[parent] = leaf
                            THEN [V6 EXCEPT ![parent] = right]
                            ELSE V6
                 /\ V12' =
                       [V12 EXCEPT
                          ![leaf] =
                            [key \in O11 |->
                               IF key < pivot
                               THEN V12[leaf][key]
                               ELSE O15],
                          ![right] =
                            [key \in O11 |->
                               IF pivot <= key /\ key \in V5[leaf]
                               THEN V12[leaf][key]
                               ELSE O15]]
                 /\ V3' = IF V1 < pivot THEN leaf ELSE right
                 /\ V11' = <<>>
                 /\ V7' = ADD_TO_LEAF
    /\ UNCHANGED <<V9, V4, V1, V8, V10>>

\* A8 makes a fresh inner root above two leaves.
A8 ==
    /\ V7 = SPLIT_ROOT_LEAF
    /\ V4[V9] = "leaf"
    /\ Cardinality(V5[V9]) = MaxOccupancy
    /\ V1 \notin V5[V9]
    /\ Cardinality(O3) >= 3
    /\ LET oldRoot == V9
           splitKeys == V5[oldRoot] \cup {V1}
           pivot == O21(splitKeys)
       IN \E newRoot, right \in O3 :
          /\ newRoot # right
          /\ V9' = newRoot
          /\ V4' = [V4 EXCEPT ![newRoot] = "inner"]
          /\ V5' =
                [V5 EXCEPT
                   ![newRoot] = {pivot},
                   ![oldRoot] = {key \in V5[oldRoot] : key < pivot},
                   ![right] = {key \in V5[oldRoot] : pivot <= key}]
          /\ V2' =
                [V2 EXCEPT
                   ![newRoot] =
                     [key \in O11 |->
                        IF key = pivot THEN oldRoot ELSE O17]]
          /\ V6' = [V6 EXCEPT ![newRoot] = right]
          /\ V12' =
                [V12 EXCEPT
                   ![newRoot] = [key \in O11 |-> O15],
                   ![oldRoot] =
                     [key \in O11 |->
                        IF key < pivot
                        THEN V12[oldRoot][key]
                        ELSE O15],
                   ![right] =
                     [key \in O11 |->
                        IF pivot <= key /\ key \in V5[oldRoot]
                        THEN V12[oldRoot][key]
                        ELSE O15]]
          /\ V3' = IF V1 < pivot THEN oldRoot ELSE right
          /\ V11' = <<>>
          /\ V7' = ADD_TO_LEAF
    /\ UNCHANGED <<V1, V8, V10>>

\* A7 splits a full inner root. It does not split another inner node.
A7 ==
    /\ V7 = SPLIT_ROOT_INNER
    /\ V4[V9] = "inner"
    /\ Cardinality(V5[V9]) = MaxOccupancy
    /\ Len(V11) >= 2
    /\ V11[Len(V11)] = V9
    /\ Cardinality(O3) >= 3
    /\ LET oldRoot == V9
           pivot == O21(V5[oldRoot])
           rest == SubSeq(V11, 1, Len(V11) - 1)
       IN \E newRoot, right \in O3 :
          /\ newRoot # right
          /\ V9' = newRoot
          /\ V4' =
                [V4 EXCEPT
                   ![newRoot] = "inner",
                   ![right] = "inner"]
          /\ V5' =
                [V5 EXCEPT
                   ![newRoot] = {pivot},
                   ![oldRoot] = {key \in V5[oldRoot] : key < pivot},
                   ![right] = {key \in V5[oldRoot] : pivot < key}]
          /\ V2' =
                [V2 EXCEPT
                   ![newRoot] =
                     [key \in O11 |->
                        IF key = pivot THEN oldRoot ELSE O17],
                   ![oldRoot] =
                     [key \in O11 |->
                        IF key < pivot
                        THEN V2[oldRoot][key]
                        ELSE O17],
                   ![right] =
                     [key \in O11 |->
                        IF pivot < key
                        THEN V2[oldRoot][key]
                        ELSE O17]]
          /\ V6' =
                [V6 EXCEPT
                   ![newRoot] = right,
                   ![oldRoot] = V2[oldRoot][pivot],
                   ![right] = V6[oldRoot]]
          /\ V12' =
                [V12 EXCEPT
                   ![newRoot] = [key \in O11 |-> O15],
                   ![oldRoot] = [key \in O11 |-> O15],
                   ![right] = [key \in O11 |-> O15]]
          /\ V3' = V3
          /\ V11' = rest
          /\ V7' = IF V4[rest[Len(rest)]] = "leaf"
                    THEN SPLIT_LEAF
                    ELSE SPLIT_INNER
    /\ UNCHANGED <<V1, V8, V10>>

Next ==
    \/ \E key \in O11 : A3(key)
    \/ A4
    \/ \E key \in O11, val \in Vals : A5(key, val)
    \/ \E key \in O11, val \in Vals : A10(key, val)
    \/ A9
    \/ A2
    \/ A11
    \/ A1
    \/ A6
    \/ A8
    \/ A7

Spec ==
    /\ Init
    /\ [][Next]_vars
    /\ WF_V7(\E key \in O11 : A3(key))

=============================================================================
