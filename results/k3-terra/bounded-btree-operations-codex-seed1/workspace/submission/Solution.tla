---------------- MODULE Solution ----------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS Vals, MaxKey, MaxNode, MaxOccupancy,
          READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT,
          ADD_TO_LEAF, SPLIT_LEAF, SPLIT_INNER,
          SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF,
          NIL, MISSING

(*******************************************************************************
The maps in this module are total.  A key is present in a node only when it is
in V5[node].  The NIL entries in V2 and V12 are therefore not tree data.
*******************************************************************************)

O11 == 1..MaxKey
O18 == 1..MaxNode
O17 == NIL
O15 == MISSING

NodeKinds == {"leaf", "inner"}
ControlStates == {READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT,
                  ADD_TO_LEAF, SPLIT_LEAF, SPLIT_INNER,
                  SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF}

ASSUME /\ MaxKey \in Nat
       /\ MaxNode \in Nat \ {0}
       /\ MaxOccupancy \in Nat \ {0}
       /\ Cardinality(ControlStates) = 10
       /\ NIL # MISSING
       /\ NIL \notin ControlStates
       /\ MISSING \notin ControlStates

VARIABLES V9, V4, V5, V2, V6, V12,
          V3, V11, V7, V1, V8, V10

vars == <<V9, V4, V5, V2, V6, V12,
          V3, V11, V7, V1, V8, V10>>

\* A map with no child or value entries.
O3 == [key \in O11 |-> O17]

O1(node) == V4[node] = "leaf"
O8(node) == V4[node] = "inner"

\* Return the least member of a nonempty set of keys.
O16(xs) == CHOOSE x \in xs : \A y \in xs : x <= y

\* Return the child selected by an inner node for key.
O2(node, key) ==
  LET greater == {separator \in V5[node] : key < separator}
  IN IF greater = {}
        THEN V6[node]
        ELSE V2[node][O16(greater)]

RECURSIVE O4(_, _)
\* Search from node to the leaf that owns key.
O4(node, key) ==
  IF O1(node)
    THEN node
    ELSE O4(O2(node, key), key)

\* Return the parent of node, or NIL when node is the root or is detached.
O19(node) ==
  LET parents == {parent \in O18 :
                    /\ O8(parent)
                    /\ (V6[parent] = node
                        \/ \E separator \in V5[parent] :
                             V2[parent][separator] = node)}
  IN IF parents = {}
       THEN O17
       ELSE CHOOSE parent \in parents : TRUE

\* An empty leaf is free.
O9(node) ==
  /\ O1(node)
  /\ V5[node] = {}

O6 == {node \in O18 : O9(node)}

\* Return all descendants that are direct children of node.
ChildNodes(node) ==
  {child \in O18 :
     /\ (child = V6[node]
         \/ \E separator \in V5[node] : V2[node][separator] = child)}

RECURSIVE O20(_)
\* Return the data keys in the subtree rooted at node.
O20(node) ==
  IF O1(node)
    THEN V5[node]
    ELSE UNION {O20(child) : child \in ChildNodes(node)}

\* Return the set of keys stored by all leaves.
O13 == {key \in O11 : \E leaf \in O18 : /\ O1(leaf) /\ key \in V5[leaf]}

\* Use the middle key with Cardinality(keys) \div 2 keys below it.
\* This keeps both parts of a full leaf below the capacity before A1 runs.
O21(keys) ==
  CHOOSE key \in keys :
    Cardinality({other \in keys : other < key}) = Cardinality(keys) \div 2

DropLast(xs) == [index \in 1..(Len(xs) - 1) |-> xs[index]]

\* Project the concrete leaves to an abstract total key-value store.
O22 ==
  [key \in O11 |->
    IF key \in O13
      THEN LET leaf == CHOOSE n \in O18 : /\ O1(n) /\ key \in V5[n]
           IN V12[leaf][key]
      ELSE O15]

\* Every inner node has the required child pointers.
O7 ==
  \A node \in O18 :
    O8(node) =>
      /\ V6[node] \in O18
      /\ \A separator \in O11 :
           (separator \in V5[node]) <=> (V2[node][separator] \in O18)

\* A leaf has no child pointers.
O10 ==
  \A node \in O18 :
    O1(node) =>
      /\ V6[node] = O17
      /\ \A key \in O11 : V2[node][key] = O17

\* The separator intervals contain the keys of the corresponding children.
O14 ==
  \A node \in O18 :
    O8(node) =>
      /\ \A separator \in V5[node] :
           IF V2[node][separator] \in O18
             THEN /\ \A key \in O20(V2[node][separator]) : key < separator
                  /\ \A lower \in V5[node] :
                       lower < separator =>
                         \A key \in O20(V2[node][separator]) : lower <= key
             ELSE FALSE
      /\ IF V6[node] \in O18
            THEN \A separator \in V5[node] :
                   \A key \in O20(V6[node]) : separator <= key
            ELSE FALSE

\* No two leaves own the same key.
O12 ==
  \A left \in O18 :
    \A right \in O18 :
      /\ left # right
      /\ O1(left)
      /\ O1(right)
      => V5[left] \cap V5[right] = {}

\* Keep one unused node in the bounded pool.
O5 == \E node \in O18 : O9(node)

\* Check the domains and the capacity bound of the concrete state.
O23 ==
  /\ V9 \in O18
  /\ V4 \in [O18 -> NodeKinds]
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
  /\ V10 \in (Vals \cup {O15, O17, "ok", "error"})

Init ==
  /\ V9 \in O18
  /\ V4 = [node \in O18 |-> "leaf"]
  /\ V5 = [node \in O18 |-> {}]
  /\ V2 = [node \in O18 |-> O3]
  /\ V6 = [node \in O18 |-> O17]
  /\ V12 = [node \in O18 |-> O3]
  /\ V3 = O17
  /\ V11 = <<>>
  /\ V7 = READY
  /\ V1 = O17
  /\ V8 = O17
  /\ V10 = O17

\* Record a get request.
A3(key) ==
  /\ V7 = READY
  /\ key \in O11
  /\ V1' = key
  /\ V8' = O17
  /\ V10' = O17
  /\ V3' = O17
  /\ V11' = <<>>
  /\ V7' = GET_VALUE
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

\* Complete a get request.
A4 ==
  /\ V7 = GET_VALUE
  /\ V1 \in O11
  /\ LET leaf == O4(V9, V1)
     IN V10' = (IF V1 \in V5[leaf] THEN V12[leaf][V1] ELSE O15)
  /\ V7' = READY
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V3, V11, V1, V8>>

\* Record an insertion request.
A5(key, val) ==
  /\ V7 = READY
  /\ key \in O11
  /\ val \in Vals
  /\ V1' = key
  /\ V8' = val
  /\ V10' = O17
  /\ V3' = O17
  /\ V11' = <<>>
  /\ V7' = FIND_LEAF_TO_ADD
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

\* Record an update request and its target leaf.
A10(key, val) ==
  /\ V7 = READY
  /\ key \in O11
  /\ val \in Vals
  /\ V1' = key
  /\ V8' = val
  /\ V10' = O17
  /\ V3' = O4(V9, key)
  /\ V11' = <<>>
  /\ V7' = UPDATE_LEAF
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

\* Complete an update request.
A9 ==
  /\ V7 = UPDATE_LEAF
  /\ V3 \in O18
  /\ V1 \in O11
  /\ V12' =
       IF V1 \in V5[V3]
         THEN [V12 EXCEPT ![V3][V1] = V8]
         ELSE V12
  /\ V10' = (IF V1 \in V5[V3] THEN "ok" ELSE "error")
  /\ V7' = READY
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V3, V11, V1, V8>>

\* Find the target leaf for an insertion.
A2 ==
  /\ V7 = FIND_LEAF_TO_ADD
  /\ V1 \in O11
  /\ LET leaf == O4(V9, V1)
     IN /\ V3' = leaf
        /\ IF Cardinality(V5[leaf]) < MaxOccupancy
             THEN /\ V7' = ADD_TO_LEAF
                  /\ V11' = <<>>
             ELSE /\ V7' = WHICH_TO_SPLIT
                  /\ V11' = <<leaf>>
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V1, V8, V10>>

\* Build the bottom-up worklist, or choose its first split operation.
A11 ==
  /\ V7 = WHICH_TO_SPLIT
  /\ Len(V11) > 0
  /\ LET node == V11[Len(V11)]
         parent == O19(node)
     IN IF node = V9
          THEN /\ V7' = (IF O1(node) THEN SPLIT_ROOT_LEAF ELSE SPLIT_ROOT_INNER)
               /\ UNCHANGED V11
          ELSE IF /\ parent \in O18
                  /\ O8(parent)
                  /\ Cardinality(V5[parent]) = MaxOccupancy
               THEN /\ V11' = Append(V11, parent)
                    /\ UNCHANGED V7
               ELSE /\ V7' = (IF O1(node) THEN SPLIT_LEAF ELSE SPLIT_INNER)
                    /\ UNCHANGED V11
  /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V3, V1, V8, V10>>

\* Add the pending key to the selected leaf.
A1 ==
  /\ V7 = ADD_TO_LEAF
  /\ V3 \in O18
  /\ O1(V3)
  /\ V1 \in O11
  /\ (V1 \in V5[V3] \/ Cardinality(V5[V3]) < MaxOccupancy)
  /\ V5' =
       IF V1 \in V5[V3]
         THEN V5
         ELSE [V5 EXCEPT ![V3] = @ \cup {V1}]
  /\ V12' =
       IF V1 \in V5[V3]
         THEN V12
         ELSE [V12 EXCEPT ![V3][V1] = V8]
  /\ V10' = (IF V1 \in V5[V3] THEN "error" ELSE "ok")
  /\ V7' = READY
  /\ UNCHANGED <<V9, V4, V2, V6, V3, V11, V1, V8>>

\* Split a non-root leaf.  The old leaf is the left sibling.
A6 ==
  /\ V7 = SPLIT_LEAF
  /\ V3 \in O18
  /\ V3 # V9
  /\ O1(V3)
  /\ Cardinality(V5[V3]) = MaxOccupancy
  /\ Cardinality(O6) >= 2
  /\ LET parent == O19(V3)
     IN /\ parent \in O18
        /\ O8(parent)
        /\ Cardinality(V5[parent]) < MaxOccupancy
        /\ (V6[parent] = V3
            \/ \E separator \in V5[parent] : V2[parent][separator] = V3)
        /\ LET right == O16(O6)
               pivot == O21(V5[V3])
               leftKeys == {key \in V5[V3] : key < pivot}
               rightKeys == {key \in V5[V3] : pivot <= key}
               oldSeparators == {separator \in V5[parent] :
                                   V2[parent][separator] = V3}
           IN /\ pivot \notin V5[parent]
                /\ V4' = [V4 EXCEPT ![right] = "leaf"]
                /\ V5' = [V5 EXCEPT
                              ![V3] = leftKeys,
                              ![right] = rightKeys,
                              ![parent] = @ \cup {pivot}]
                /\ V2' = [V2 EXCEPT
                              ![V3] = O3,
                              ![right] = O3,
                              ![parent] =
                                [key \in O11 |->
                                  IF key = pivot
                                    THEN V3
                                  ELSE IF key \in oldSeparators
                                    THEN right
                                    ELSE V2[parent][key]]]
                /\ V6' = [V6 EXCEPT
                              ![V3] = O17,
                              ![right] = O17,
                              ![parent] =
                                IF V6[parent] = V3 THEN right ELSE V6[parent]]
                /\ V12' = [V12 EXCEPT
                               ![V3] =
                                 [key \in O11 |->
                                   IF key \in leftKeys THEN V12[V3][key] ELSE O17],
                               ![right] =
                                 [key \in O11 |->
                                   IF key \in rightKeys THEN V12[V3][key] ELSE O17]]
                /\ V3' = (IF V1 < pivot THEN V3 ELSE right)
                /\ V11' = <<>>
                /\ V7' = ADD_TO_LEAF
                /\ UNCHANGED <<V9, V1, V8, V10>>

\* Split a full root leaf into two leaves below a new inner root.
A8 ==
  /\ V7 = SPLIT_ROOT_LEAF
  /\ V3 = V9
  /\ O1(V9)
  /\ Cardinality(V5[V9]) = MaxOccupancy
  /\ Cardinality(O6) >= 3
  /\ LET right == O16(O6)
         newRoot == O16(O6 \ {right})
         oldRoot == V9
         pivot == O21(V5[oldRoot])
         leftKeys == {key \in V5[oldRoot] : key < pivot}
         rightKeys == {key \in V5[oldRoot] : pivot <= key}
     IN /\ V9' = newRoot
            /\ V4' = [V4 EXCEPT ![right] = "leaf", ![newRoot] = "inner"]
            /\ V5' = [V5 EXCEPT
                          ![oldRoot] = leftKeys,
                          ![right] = rightKeys,
                          ![newRoot] = {pivot}]
            /\ V2' = [V2 EXCEPT
                          ![oldRoot] = O3,
                          ![right] = O3,
                          ![newRoot] =
                            [key \in O11 |->
                              IF key = pivot THEN oldRoot ELSE O17]]
            /\ V6' = [V6 EXCEPT
                          ![oldRoot] = O17,
                          ![right] = O17,
                          ![newRoot] = right]
            /\ V12' = [V12 EXCEPT
                           ![oldRoot] =
                             [key \in O11 |->
                               IF key \in leftKeys THEN V12[oldRoot][key] ELSE O17],
                           ![right] =
                             [key \in O11 |->
                               IF key \in rightKeys THEN V12[oldRoot][key] ELSE O17],
                           ![newRoot] = O3]
            /\ V3' = (IF V1 < pivot THEN oldRoot ELSE right)
            /\ V11' = <<>>
            /\ V7' = ADD_TO_LEAF
            /\ UNCHANGED <<V1, V8, V10>>

\* Split a full inner root.  There is deliberately no ordinary-inner split.
A7 ==
  /\ V7 = SPLIT_ROOT_INNER
  /\ Len(V11) > 0
  /\ V11[Len(V11)] = V9
  /\ O8(V9)
  /\ Cardinality(V5[V9]) = MaxOccupancy
  /\ Cardinality(O6) >= 3
  /\ LET right == O16(O6)
         newRoot == O16(O6 \ {right})
         oldRoot == V9
         pivot == O21(V5[oldRoot])
         leftKeys == {key \in V5[oldRoot] : key < pivot}
         rightKeys == {key \in V5[oldRoot] : pivot < key}
     IN /\ V9' = newRoot
            /\ V4' = [V4 EXCEPT ![right] = "inner", ![newRoot] = "inner"]
            /\ V5' = [V5 EXCEPT
                          ![oldRoot] = leftKeys,
                          ![right] = rightKeys,
                          ![newRoot] = {pivot}]
            /\ V2' = [V2 EXCEPT
                          ![oldRoot] =
                            [key \in O11 |->
                              IF key \in leftKeys THEN V2[oldRoot][key] ELSE O17],
                          ![right] =
                            [key \in O11 |->
                              IF key \in rightKeys THEN V2[oldRoot][key] ELSE O17],
                          ![newRoot] =
                            [key \in O11 |->
                              IF key = pivot THEN oldRoot ELSE O17]]
            /\ V6' = [V6 EXCEPT
                          ![oldRoot] = V2[oldRoot][pivot],
                          ![right] = V6[oldRoot],
                          ![newRoot] = right]
            /\ V12' = [V12 EXCEPT
                           ![oldRoot] = O3,
                           ![right] = O3,
                           ![newRoot] = O3]
            /\ V11' = DropLast(V11)
            /\ V7' = WHICH_TO_SPLIT
            /\ UNCHANGED <<V3, V1, V8, V10>>

Next ==
  \/ \E key \in O11 : A3(key)
  \/ A4
  \/ \E key \in O11 : \E val \in Vals : A5(key, val)
  \/ \E key \in O11 : \E val \in Vals : A10(key, val)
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
  /\ WF_vars(\E key \in O11 : A3(key))

=============================================================================
