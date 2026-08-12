------------------------------- MODULE Solution -------------------------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS Vals, MaxKey, MaxNode, MaxOccupancy,
          READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT,
          ADD_TO_LEAF, SPLIT_LEAF, SPLIT_INNER,
          SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF,
          NIL, MISSING

VARIABLES V9, V4, V5, V2, V6, V12,
          V3, V11, V7, V1, V8, V10

vars == <<V9, V4, V5, V2, V6, V12, V3, V11, V7, V1, V8, V10>>

\* Node kinds are local values. A leaf with no keys is available for use.
Leaf == "leaf"
Inner == "inner"

O11 == 1..MaxKey
O18 == 1..MaxNode
O17 == NIL
O15 == MISSING

O1(node) == V4[node] = Leaf

O8(node) == /\ O1(node)
            /\ V5[node] = {}

O3 == {node \in O18 : O8(node)}

\* FirstFree uses the lowest available node identifier.
FirstFree(nodes) ==
    CHOOSE node \in nodes :
        \A other \in nodes : node <= other

O9(node) ==
    IF V4[node] = Inner
    THEN {V2[node][key] : key \in V5[node]} \cup {V6[node]}
    ELSE {}

\* O2 gives the child selected by an inner node. A separator owns its
\* left child. Therefore equality goes to the child on its right.
O2(node, key) ==
    LET greater == {separator \in V5[node] : key < separator}
    IN IF greater = {}
       THEN V6[node]
       ELSE V2[node][CHOOSE separator \in greater :
                          \A other \in greater : separator <= other]

RECURSIVE O4(_, _)
O4(node, key) ==
    IF O1(node)
    THEN node
    ELSE O4(O2(node, key), key)

\* O16 returns the last member of a nonempty sequence.
O16(xs) == xs[Len(xs)]

\* O20 gives the number of keys below the split separator. O21 selects
\* the first key of the right part. This leaves space for one later insert.
O20(n) == n \div 2

O21(keys) ==
    CHOOSE pivot \in keys :
        Cardinality({key \in keys : key < pivot}) = O20(Cardinality(keys))

ParentSet(child) ==
    {node \in O18 :
        /\ V4[node] = Inner
        /\ (V6[node] = child \/
            \E separator \in V5[node] : V2[node][separator] = child)}

Parent(child) == CHOOSE node \in ParentSet(child) : TRUE

\* O19 is the set of keys in the leaves below a node.
RECURSIVE O19(_)
O19(node) ==
    IF O1(node)
    THEN V5[node]
    ELSE UNION {O19(child) : child \in O9(node)}

O6 == {node \in O18 : O1(node)}
O13 == UNION {V5[node] : node \in O6}

\* O22 is the abstract key-value store obtained from all leaves.
O22 ==
    [key \in O11 |->
        IF key \in O13
        THEN LET node == CHOOSE leaf \in O6 : key \in V5[leaf]
             IN V12[node][key]
        ELSE O15]

\* Every inner node has a rightmost child. No leaf has one.
O7 ==
    \A node \in O18 :
        V4[node] = Inner => V6[node] # O17

O10 ==
    \A node \in O18 :
        V4[node] = Leaf => V6[node] = O17

\* A child under separator k contains keys in the interval ending at k.
\* The rightmost child contains keys at or above every separator.
O14 ==
    \A node \in O18 :
        V4[node] = Inner =>
            /\ \A separator \in V5[node] :
                /\ \A key \in O19(V2[node][separator]) : key < separator
                /\ \A lower \in V5[node] :
                    lower < separator =>
                        \A key \in O19(V2[node][separator]) : lower <= key
            /\ \A key \in O19(V6[node]) :
                \A separator \in V5[node] : separator <= key

\* A leaf key occurs in at most one leaf.
O12 ==
    \A left \in O6 :
        \A right \in O6 :
            left # right => V5[left] \cap V5[right] = {}

\* At least one empty leaf remains in the finite pool.
O5 == \E node \in O18 : O8(node)

ControlStates == {READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT,
                  ADD_TO_LEAF, SPLIT_LEAF, SPLIT_INNER,
                  SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF}

BlankChildren == [key \in O11 |-> O17]
BlankValues == [key \in O11 |-> O17]

\* O23 checks the domains of all state variables.
O23 ==
    /\ V9 \in O18
    /\ V4 \in [O18 -> {Leaf, Inner}]
    /\ V5 \in [O18 -> SUBSET O11]
    /\ \A node \in O18 : Cardinality(V5[node]) <= MaxOccupancy
    /\ V2 \in [O18 -> [O11 -> (O18 \cup {O17})]]
    /\ V6 \in [O18 -> (O18 \cup {O17})]
    /\ V12 \in [O18 -> [O11 -> (Vals \cup {O17})]]
    /\ V3 \in (O18 \cup {O17})
    /\ V11 \in Seq(O18)
    /\ V7 \in ControlStates
    /\ V1 \in (O11 \cup {O17})
    /\ V8 \in (Vals \cup {O17})
    /\ V10 \in (Vals \cup {"ok", "error", O15, O17})

Init ==
    /\ V9 \in O18
    /\ V4 = [node \in O18 |-> Leaf]
    /\ V5 = [node \in O18 |-> {}]
    /\ V2 = [node \in O18 |-> BlankChildren]
    /\ V6 = [node \in O18 |-> O17]
    /\ V12 = [node \in O18 |-> BlankValues]
    /\ V3 = O17
    /\ V11 = <<>>
    /\ V7 = READY
    /\ V1 = O17
    /\ V8 = O17
    /\ V10 = O17

\* A3 records a get request.
A3(key) ==
    /\ V7 = READY
    /\ key \in O11
    /\ V7' = GET_VALUE
    /\ V1' = key
    /\ V8' = O17
    /\ V10' = O17
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V3, V11>>

\* A4 performs the get at one leaf.
A4 ==
    /\ V7 = GET_VALUE
    /\ LET leaf == O4(V9, V1)
       IN V10' = IF V1 \in V5[leaf] THEN V12[leaf][V1] ELSE O15
    /\ V7' = READY
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V3, V11, V1, V8>>

\* A5 records an insert request.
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

\* A10 records an update request and finds its target leaf.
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

\* A9 changes a value only when the key exists.
A9 ==
    /\ V7 = UPDATE_LEAF
    /\ V3 \in O18
    /\ V7' = READY
    /\ V10' = IF V1 \in V5[V3] THEN "ok" ELSE "error"
    /\ V12' =
        IF V1 \in V5[V3]
        THEN [V12 EXCEPT ![V3][V1] = V8]
        ELSE V12
    /\ V3' = O17
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V1, V8>>

\* A2 finds the insert leaf. A full leaf starts the bottom-up worklist.
A2 ==
    /\ V7 = FIND_LEAF_TO_ADD
    /\ LET leaf == O4(V9, V1)
       IN /\ V3' = leaf
          /\ IF Cardinality(V5[leaf]) < MaxOccupancy
             THEN /\ V7' = ADD_TO_LEAF
                  /\ V11' = <<>>
             ELSE /\ V7' = WHICH_TO_SPLIT
                  /\ V11' = <<leaf>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V1, V8, V10>>

\* A11 extends the full-node worklist, or selects the next split action.
A11 ==
    /\ V7 = WHICH_TO_SPLIT
    /\ Len(V11) > 0
    /\ LET node == O16(V11)
       IN IF node = V9
          THEN /\ V7' = IF V4[node] = Leaf
                           THEN SPLIT_ROOT_LEAF
                           ELSE SPLIT_ROOT_INNER
               /\ UNCHANGED V11
          ELSE LET parent == Parent(node)
               IN IF Cardinality(V5[parent]) = MaxOccupancy
                  THEN /\ V7' = WHICH_TO_SPLIT
                       /\ V11' = Append(V11, parent)
                  ELSE /\ V7' = IF V4[node] = Leaf
                                  THEN SPLIT_LEAF
                                  ELSE SPLIT_INNER
                       /\ UNCHANGED V11
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V3, V1, V8, V10>>

\* A1 adds the requested key to the selected leaf. It rejects duplicates.
A1 ==
    /\ V7 = ADD_TO_LEAF
    /\ V3 \in O18
    /\ V4[V3] = Leaf
    /\ Cardinality(V5[V3]) < MaxOccupancy
    /\ V7' = READY
    /\ V10' = IF V1 \in V5[V3] THEN "error" ELSE "ok"
    /\ V5' = IF V1 \in V5[V3]
              THEN V5
              ELSE [V5 EXCEPT ![V3] = @ \cup {V1}]
    /\ V12' = IF V1 \in V5[V3]
               THEN V12
               ELSE [V12 EXCEPT ![V3][V1] = V8]
    /\ V3' = O17
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V2, V6, V1, V8>>

\* A6 splits one leaf below a nonfull parent.
A6 ==
    /\ V7 = SPLIT_LEAF
    /\ V3 \in O18
    /\ V4[V3] = Leaf
    /\ Cardinality(V5[V3]) = MaxOccupancy
    /\ ParentSet(V3) # {}
    /\ LET leaf == V3 IN
       LET parent == Parent(leaf) IN
       LET pivot == O21(V5[leaf]) IN
       LET leftKeys == {key \in V5[leaf] : key < pivot} IN
       LET rightKeys == {key \in V5[leaf] : pivot <= key} IN
       LET oldSeparators == {key \in V5[parent] : V2[parent][key] = leaf} IN
       LET free == O3 \ {V9} IN
       LET right == FirstFree(free) IN
       /\ Cardinality(V5[parent]) < MaxOccupancy
       /\ Cardinality(free) > 1
       /\ V7' = ADD_TO_LEAF
       /\ V3' = IF V1 < pivot THEN leaf ELSE right
       /\ V11' = <<>>
       /\ V5' = [V5 EXCEPT
                    ![leaf] = leftKeys,
                    ![right] = rightKeys,
                    ![parent] = @ \cup {pivot}]
       /\ V4' = [V4 EXCEPT ![right] = Leaf]
       /\ V2' = [V2 EXCEPT
                    ![right] = BlankChildren,
                    ![parent] =
                      [key \in O11 |->
                          IF key = pivot THEN leaf
                          ELSE IF key \in oldSeparators THEN right
                          ELSE V2[parent][key]]]
       /\ V6' = [V6 EXCEPT
                    ![right] = O17,
                    ![parent] = IF V6[parent] = leaf THEN right ELSE @]
       /\ V12' = [V12 EXCEPT
                     ![leaf] = [key \in O11 |->
                                 IF key \in leftKeys THEN V12[leaf][key]
                                 ELSE O17],
                     ![right] = [key \in O11 |->
                                  IF key \in rightKeys THEN V12[leaf][key]
                                  ELSE O17]]
       /\ UNCHANGED <<V9, V1, V8, V10>>

\* A8 makes a new inner root above a full root leaf.
A8 ==
    /\ V7 = SPLIT_ROOT_LEAF
    /\ V9 = V3
    /\ V4[V9] = Leaf
    /\ Cardinality(V5[V9]) = MaxOccupancy
    /\ LET oldRoot == V9 IN
       LET pivot == O21(V5[oldRoot]) IN
       LET leftKeys == {key \in V5[oldRoot] : key < pivot} IN
       LET rightKeys == {key \in V5[oldRoot] : pivot <= key} IN
       LET free == O3 IN
       LET newRoot == FirstFree(free) IN
       LET right == FirstFree(free \ {newRoot}) IN
       /\ Cardinality(free) > 2
       /\ V9' = newRoot
       /\ V7' = ADD_TO_LEAF
       /\ V3' = IF V1 < pivot THEN oldRoot ELSE right
       /\ V11' = <<>>
       /\ V4' = [V4 EXCEPT ![newRoot] = Inner,
                             ![right] = Leaf]
       /\ V5' = [V5 EXCEPT ![oldRoot] = leftKeys,
                             ![newRoot] = {pivot},
                             ![right] = rightKeys]
       /\ V2' = [V2 EXCEPT
                    ![oldRoot] = BlankChildren,
                    ![newRoot] = [key \in O11 |->
                                   IF key = pivot THEN oldRoot ELSE O17],
                    ![right] = BlankChildren]
       /\ V6' = [V6 EXCEPT ![oldRoot] = O17,
                             ![newRoot] = right,
                             ![right] = O17]
       /\ V12' = [V12 EXCEPT
                     ![oldRoot] = [key \in O11 |->
                                    IF key \in leftKeys
                                    THEN V12[oldRoot][key]
                                    ELSE O17],
                     ![newRoot] = BlankValues,
                     ![right] = [key \in O11 |->
                                  IF key \in rightKeys
                                  THEN V12[oldRoot][key]
                                  ELSE O17]]
       /\ UNCHANGED <<V1, V8, V10>>

\* A7 splits a full inner root. The old root becomes its left child.
A7 ==
    /\ V7 = SPLIT_ROOT_INNER
    /\ Len(V11) > 0
    /\ O16(V11) = V9
    /\ V4[V9] = Inner
    /\ Cardinality(V5[V9]) = MaxOccupancy
    /\ LET oldRoot == V9 IN
       LET pivot == O21(V5[oldRoot]) IN
       LET leftKeys == {key \in V5[oldRoot] : key < pivot} IN
       LET rightKeys == {key \in V5[oldRoot] : pivot < key} IN
       LET free == O3 IN
       LET newRoot == FirstFree(free) IN
       LET right == FirstFree(free \ {newRoot}) IN
       /\ Cardinality(free) > 2
       /\ V9' = newRoot
       /\ V7' = WHICH_TO_SPLIT
       /\ V3' = V3
       /\ V11' = SubSeq(V11, 1, Len(V11) - 1)
       /\ V4' = [V4 EXCEPT ![newRoot] = Inner,
                             ![right] = Inner]
       /\ V5' = [V5 EXCEPT ![oldRoot] = leftKeys,
                             ![newRoot] = {pivot},
                             ![right] = rightKeys]
       /\ V2' = [V2 EXCEPT
                    ![oldRoot] = [key \in O11 |->
                                 IF key \in leftKeys THEN V2[oldRoot][key]
                                 ELSE O17],
                    ![newRoot] = [key \in O11 |->
                                 IF key = pivot THEN oldRoot ELSE O17],
                    ![right] = [key \in O11 |->
                                 IF key \in rightKeys THEN V2[oldRoot][key]
                                 ELSE O17]]
       /\ V6' = [V6 EXCEPT
                    ![oldRoot] = V2[oldRoot][pivot],
                    ![newRoot] = right,
                    ![right] = V6[oldRoot]]
       /\ V12' = [V12 EXCEPT
                     ![oldRoot] = BlankValues,
                     ![newRoot] = BlankValues,
                     ![right] = BlankValues]
       /\ UNCHANGED <<V1, V8, V10>>

\* There is deliberately no action for SPLIT_INNER.
Next ==
    (\E key \in O11 : A3(key))
    \/ A4
    \/ (\E key \in O11 : \E val \in Vals : A5(key, val))
    \/ (\E key \in O11 : \E val \in Vals : A10(key, val))
    \/ A9
    \/ A2
    \/ A11
    \/ A1
    \/ A6
    \/ A8
    \/ A7

Spec == Init /\ [][Next]_vars /\ WF_vars(\E key \in O11 : A3(key))

=============================================================================
