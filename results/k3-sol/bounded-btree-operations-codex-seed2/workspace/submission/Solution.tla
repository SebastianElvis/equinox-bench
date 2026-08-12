------------------------------ MODULE Solution ------------------------------
EXTENDS Naturals, FiniteSets, Sequences, TLC

CONSTANTS Vals, MaxKey, MaxNode, MaxOccupancy,
          READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT,
          ADD_TO_LEAF, SPLIT_LEAF, SPLIT_INNER,
          SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF,
          NIL, MISSING

VARIABLES V9, V4, V5, V2, V6, V12,
          V3, V11, V7, V1, V8, V10

vars == <<V9, V4, V5, V2, V6, V12,
          V3, V11, V7, V1, V8, V10>>

ValuePermutations == Permutations(Vals)

O11 == 1..MaxKey
O18 == 1..MaxNode
O17 == NIL
O15 == MISSING

O3 == "leaf"
O6 == "inner"

O13 == {READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT,
        ADD_TO_LEAF, SPLIT_LEAF, SPLIT_INNER,
        SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF}

ASSUME /\ MaxKey \in Nat \ {0}
       /\ MaxNode \in Nat \ {0}
       /\ MaxOccupancy \in Nat \ {0}
       /\ Vals # {}
       /\ O17 \notin O18
       /\ O17 \notin O11
       /\ O17 \notin Vals
       /\ O15 \notin O18
       /\ O15 \notin O11
       /\ O15 \notin Vals
       /\ O17 # O15
       /\ O15 \notin {"ok", "error"}
       /\ Cardinality(O13) = 10

\* O8 says that a node has reached its key limit.
O8(node) == Cardinality(V5[node]) = MaxOccupancy

\* O1 identifies the empty leaf representation used for a free node.
O1(node) == /\ node \in O18
            /\ V4[node] = O3
            /\ V5[node] = {}

O9(node) ==
    IF node \notin O18 \/ V4[node] = O3
    THEN {}
    ELSE {V2[node][key] : key \in V5[node]} \cup {V6[node]}

ReferencedNodes == UNION {O9(node) : node \in O18}

FreeNodes == {node \in O18 :
                O1(node) /\ node # V9 /\ node \notin ReferencedNodes}

\* Select the least member of a nonempty integer set.
O16(xs) == CHOOSE item \in xs : \A other \in xs : item <= other

\* An inner node routes to the child below the least larger separator.
O2(node, key) ==
    LET larger == {separator \in V5[node] : key < separator}
    IN IF larger = {}
       THEN V6[node]
       ELSE V2[node][O16(larger)]

RECURSIVE FindLeafWithFuel(_, _, _)
FindLeafWithFuel(node, key, fuel) ==
    IF fuel = 0 \/ node \notin O18 \/ V4[node] = O3
    THEN node
    ELSE FindLeafWithFuel(O2(node, key), key, fuel - 1)

O4(node, key) == FindLeafWithFuel(node, key, MaxNode)

O19(node) ==
    LET parents == {parent \in O18 :
                      V4[parent] = O6 /\ node \in O9(parent)}
    IN IF parents = {}
       THEN O17
       ELSE CHOOSE parent \in parents : TRUE

\* O20 is the lower half count for a split.
O20(n) == n \div 2

O21(keys) ==
    CHOOSE pivot \in keys :
      Cardinality({key \in keys : key < pivot}) = O20(Cardinality(keys))

DropLast(xs) ==
    IF Len(xs) = 0 THEN <<>> ELSE SubSeq(xs, 1, Len(xs) - 1)

RECURSIVE DescendantsWithFuel(_, _)
DescendantsWithFuel(node, fuel) ==
    IF fuel = 0 \/ node \notin O18 \/ V4[node] = O3
    THEN {node}
    ELSE {node} \cup
         UNION {DescendantsWithFuel(child, fuel - 1) : child \in O9(node)}

Descendants(node) == DescendantsWithFuel(node, MaxNode)

LeafKeysBelow(node) ==
    LET leaves == {candidate \in Descendants(node) :
                     candidate \in O18 /\ V4[candidate] = O3}
    IN UNION {V5[leaf] : leaf \in leaves}

\* Every inner node has all required child links.
O7 ==
    \A node \in O18 :
      V4[node] = O6 =>
        /\ V6[node] \in O18
        /\ \A key \in V5[node] : V2[node][key] \in O18
        /\ Cardinality(O9(node)) = Cardinality(V5[node]) + 1

\* A leaf has no child links. An unused key slot has no child link.
O10 ==
    \A node \in O18 :
      /\ V4[node] = O3 =>
           /\ V6[node] = O17
           /\ \A key \in O11 : V2[node][key] = O17
      /\ V4[node] = O6 =>
           \A key \in O11 \ V5[node] : V2[node][key] = O17

\* Child subtrees stay inside the intervals selected by separators.
O14 ==
    \A node \in O18 :
      V4[node] = O6 =>
        /\ \A separator \in V5[node] :
             /\ \A key \in LeafKeysBelow(V2[node][separator]) :
                    key < separator
             /\ \A lower \in V5[node] :
                  lower < separator =>
                    \A key \in LeafKeysBelow(V2[node][separator]) :
                      lower <= key
        /\ \A separator \in V5[node] :
             \A key \in LeafKeysBelow(V6[node]) : separator <= key

\* A key occurs in at most one leaf.
O12 ==
    \A left, right \in O18 :
      /\ V4[left] = O3
      /\ V4[right] = O3
      /\ left # right
      => V5[left] \cap V5[right] = {}

\* The finite pool always has an unreferenced empty leaf.
O5 == FreeNodes # {}

\* O22 is the abstract key-to-value view of all leaves.
O22 ==
    [key \in O11 |->
      LET holders == {node \in O18 :
                        V4[node] = O3 /\ key \in V5[node]}
      IN IF holders = {}
         THEN O15
         ELSE V12[CHOOSE node \in holders : TRUE][key]]

O23 ==
    /\ V9 \in O18
    /\ V4 \in [O18 -> {O3, O6}]
    /\ V5 \in [O18 -> SUBSET O11]
    /\ V2 \in [O18 -> [O11 -> O18 \cup {O17}]]
    /\ V6 \in [O18 -> O18 \cup {O17}]
    /\ V12 \in [O18 -> [O11 -> Vals \cup {O15}]]
    /\ V3 \in O18 \cup {O17}
    /\ V11 \in Seq(O18)
    /\ V7 \in O11 \cup {O17}
    /\ V1 \in Vals \cup {O15}
    /\ V8 \in Vals \cup {O15, "ok", "error"}
    /\ V10 \in O13
    /\ \A node \in O18 : Cardinality(V5[node]) <= MaxOccupancy
    /\ \A index \in 1..Len(V11) :
         \A other \in 1..Len(V11) :
           index # other => V11[index] # V11[other]

Init ==
    /\ V9 \in O18
    /\ V4 = [node \in O18 |-> O3]
    /\ V5 = [node \in O18 |-> {}]
    /\ V2 = [node \in O18 |-> [key \in O11 |-> O17]]
    /\ V6 = [node \in O18 |-> O17]
    /\ V12 = [node \in O18 |-> [key \in O11 |-> O15]]
    /\ V3 = O17
    /\ V11 = <<>>
    /\ V7 = O17
    /\ V1 = O15
    /\ V8 = O15
    /\ V10 = READY

A3(key) ==
    /\ V10 = READY
    /\ key \in O11
    /\ V7' = key
    /\ V8' = O15
    /\ V10' = GET_VALUE
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12,
                    V3, V11, V1>>

A4 ==
    /\ V10 = GET_VALUE
    /\ LET leaf == O4(V9, V7)
           result == IF V7 \in V5[leaf]
                     THEN V12[leaf][V7]
                     ELSE O15
       IN V8' = result
    /\ V10' = READY
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12,
                    V3, V11, V7, V1>>

A5(key, val) ==
    /\ V10 = READY
    /\ key \in O11
    /\ val \in Vals
    /\ V7' = key
    /\ V1' = val
    /\ V8' = O15
    /\ V10' = FIND_LEAF_TO_ADD
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V3, V11>>

A10(key, val) ==
    /\ V10 = READY
    /\ key \in O11
    /\ val \in Vals
    /\ V7' = key
    /\ V1' = val
    /\ V3' = O4(V9, key)
    /\ V8' = O15
    /\ V10' = UPDATE_LEAF
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V11>>

A9 ==
    /\ V10 = UPDATE_LEAF
    /\ IF V7 \in V5[V3]
       THEN /\ V12' = [V12 EXCEPT ![V3][V7] = V1]
            /\ V8' = "ok"
       ELSE /\ UNCHANGED V12
            /\ V8' = "error"
    /\ V10' = READY
    /\ UNCHANGED <<V9, V4, V5, V2, V6,
                    V3, V11, V7, V1>>

A2 ==
    /\ V10 = FIND_LEAF_TO_ADD
    /\ LET leaf == O4(V9, V7)
       IN /\ V3' = leaf
          /\ IF O8(leaf)
             THEN /\ V11' = <<leaf>>
                  /\ V10' = WHICH_TO_SPLIT
             ELSE /\ V11' = <<>>
                  /\ V10' = ADD_TO_LEAF
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12,
                    V7, V1, V8>>

A11 ==
    /\ V10 = WHICH_TO_SPLIT
    /\ Len(V11) > 0
    /\ LET node == V11[Len(V11)]
       IN IF node = V9
          THEN /\ V10' = IF V4[node] = O3
                           THEN SPLIT_ROOT_LEAF
                           ELSE SPLIT_ROOT_INNER
               /\ UNCHANGED V11
          ELSE LET parent == O19(node)
               IN /\ parent \in O18
                  /\ IF O8(parent)
                     THEN /\ V11' = Append(V11, parent)
                          /\ UNCHANGED V10
                     ELSE /\ V10' = IF V4[node] = O3
                                      THEN SPLIT_LEAF
                                      ELSE SPLIT_INNER
                          /\ UNCHANGED V11
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12,
                    V3, V7, V1, V8>>

A1 ==
    /\ V10 = ADD_TO_LEAF
    /\ V3 \in O18
    /\ V4[V3] = O3
    /\ IF V7 \in V5[V3]
       THEN /\ UNCHANGED <<V5, V12>>
            /\ V8' = "error"
       ELSE /\ V5' = [V5 EXCEPT ![V3] = @ \cup {V7}]
            /\ V12' = [V12 EXCEPT ![V3][V7] = V1]
            /\ V8' = "ok"
    /\ V10' = READY
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V2, V6, V3, V7, V1>>

A6 ==
    /\ V10 = SPLIT_LEAF
    /\ Len(V11) > 0
    /\ LET leaf == V11[Len(V11)]
           parent == O19(leaf)
           pivot == O21(V5[leaf])
           leftKeys == {key \in V5[leaf] : key < pivot}
           rightKeys == {key \in V5[leaf] : pivot <= key}
       IN /\ leaf \in O18
          /\ V4[leaf] = O3
          /\ O8(leaf)
          /\ parent \in O18
          /\ V4[parent] = O6
          /\ ~O8(parent)
          /\ LET right == CHOOSE node \in FreeNodes : TRUE
                 oldValues == V12[leaf]
                 oldParentChildren == V2[parent]
                 isRightmost == V6[parent] = leaf
                 upperSet == {separator \in V5[parent] :
                                oldParentChildren[separator] = leaf}
                 upper == IF upperSet = {}
                          THEN O17
                          ELSE CHOOSE separator \in upperSet : TRUE
                 newParentChildren ==
                   [key \in O11 |->
                     IF key = pivot
                     THEN leaf
                     ELSE IF ~isRightmost /\ key = upper
                          THEN right
                          ELSE oldParentChildren[key]]
             IN /\ right \in FreeNodes
                /\ FreeNodes \ {right} # {}
                /\ isRightmost \/ upperSet # {}
                /\ V4' = [V4 EXCEPT ![right] = O3]
                /\ V5' = [V5 EXCEPT
                             ![leaf] = leftKeys,
                             ![right] = rightKeys,
                             ![parent] = @ \cup {pivot}]
                /\ V2' = [V2 EXCEPT
                             ![leaf] = [key \in O11 |-> O17],
                             ![right] = [key \in O11 |-> O17],
                             ![parent] = newParentChildren]
                /\ V6' = [V6 EXCEPT
                             ![leaf] = O17,
                             ![right] = O17,
                             ![parent] = IF isRightmost THEN right ELSE @]
                /\ V12' = [V12 EXCEPT
                              ![leaf] = [key \in O11 |->
                                          IF key \in leftKeys
                                          THEN oldValues[key] ELSE O15],
                              ![right] = [key \in O11 |->
                                           IF key \in rightKeys
                                           THEN oldValues[key] ELSE O15],
                              ![parent] = [key \in O11 |-> O15]]
                /\ V3' = IF V7 < pivot THEN leaf ELSE right
                /\ V11' = DropLast(V11)
                /\ V10' = IF Len(DropLast(V11)) = 0
                           THEN ADD_TO_LEAF
                           ELSE WHICH_TO_SPLIT
    /\ UNCHANGED <<V9, V7, V1, V8>>

A8 ==
    /\ V10 = SPLIT_ROOT_LEAF
    /\ V4[V9] = O3
    /\ O8(V9)
    /\ LET oldRoot == V9
           pivot == O21(V5[oldRoot])
           leftKeys == {key \in V5[oldRoot] : key < pivot}
           rightKeys == {key \in V5[oldRoot] : pivot <= key}
       IN LET right == CHOOSE node \in FreeNodes : TRUE
              newRoot == CHOOSE node \in FreeNodes \ {right} : TRUE
              oldValues == V12[oldRoot]
          IN /\ right \in FreeNodes
             /\ newRoot \in FreeNodes \ {right}
             /\ FreeNodes \ {right, newRoot} # {}
             /\ V9' = newRoot
             /\ V4' = [V4 EXCEPT
                          ![oldRoot] = O3,
                          ![right] = O3,
                          ![newRoot] = O6]
             /\ V5' = [V5 EXCEPT
                          ![oldRoot] = leftKeys,
                          ![right] = rightKeys,
                          ![newRoot] = {pivot}]
             /\ V2' = [V2 EXCEPT
                          ![oldRoot] = [key \in O11 |-> O17],
                          ![right] = [key \in O11 |-> O17],
                          ![newRoot] = [key \in O11 |->
                                          IF key = pivot
                                          THEN oldRoot ELSE O17]]
             /\ V6' = [V6 EXCEPT
                          ![oldRoot] = O17,
                          ![right] = O17,
                          ![newRoot] = right]
             /\ V12' = [V12 EXCEPT
                           ![oldRoot] = [key \in O11 |->
                                          IF key \in leftKeys
                                          THEN oldValues[key] ELSE O15],
                           ![right] = [key \in O11 |->
                                        IF key \in rightKeys
                                        THEN oldValues[key] ELSE O15],
                           ![newRoot] = [key \in O11 |-> O15]]
             /\ V3' = IF V7 < pivot THEN oldRoot ELSE right
             /\ V11' = DropLast(V11)
             /\ V10' = IF Len(DropLast(V11)) = 0
                        THEN ADD_TO_LEAF
                        ELSE WHICH_TO_SPLIT
    /\ UNCHANGED <<V7, V1, V8>>

A7 ==
    /\ V10 = SPLIT_ROOT_INNER
    /\ V4[V9] = O6
    /\ O8(V9)
    /\ LET oldRoot == V9
           pivot == O21(V5[oldRoot])
           leftKeys == {key \in V5[oldRoot] : key < pivot}
           rightKeys == {key \in V5[oldRoot] : pivot < key}
       IN LET right == CHOOSE node \in FreeNodes : TRUE
              newRoot == CHOOSE node \in FreeNodes \ {right} : TRUE
              oldChildren == V2[oldRoot]
              oldRightmost == V6[oldRoot]
          IN /\ right \in FreeNodes
             /\ newRoot \in FreeNodes \ {right}
             /\ FreeNodes \ {right, newRoot} # {}
             /\ V9' = newRoot
             /\ V4' = [V4 EXCEPT
                          ![oldRoot] = O6,
                          ![right] = O6,
                          ![newRoot] = O6]
             /\ V5' = [V5 EXCEPT
                          ![oldRoot] = leftKeys,
                          ![right] = rightKeys,
                          ![newRoot] = {pivot}]
             /\ V2' = [V2 EXCEPT
                          ![oldRoot] = [key \in O11 |->
                                          IF key \in leftKeys
                                          THEN oldChildren[key] ELSE O17],
                          ![right] = [key \in O11 |->
                                        IF key \in rightKeys
                                        THEN oldChildren[key] ELSE O17],
                          ![newRoot] = [key \in O11 |->
                                          IF key = pivot
                                          THEN oldRoot ELSE O17]]
             /\ V6' = [V6 EXCEPT
                          ![oldRoot] = oldChildren[pivot],
                          ![right] = oldRightmost,
                          ![newRoot] = right]
             /\ V12' = [V12 EXCEPT
                           ![oldRoot] = [key \in O11 |-> O15],
                           ![right] = [key \in O11 |-> O15],
                           ![newRoot] = [key \in O11 |-> O15]]
             /\ V3' = V3
             /\ V11' = DropLast(V11)
             /\ V10' = IF Len(DropLast(V11)) = 0
                        THEN ADD_TO_LEAF
                        ELSE WHICH_TO_SPLIT
    /\ UNCHANGED <<V7, V1, V8>>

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

Spec == Init /\ [][Next]_vars
             /\ WF_V10(\E key \in O11 : A3(key))

=============================================================================
