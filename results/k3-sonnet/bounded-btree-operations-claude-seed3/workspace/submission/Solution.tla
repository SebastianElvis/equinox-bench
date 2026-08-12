---------------------------- MODULE Solution ----------------------------
(* Bounded B-tree supporting get, insert, and update (no delete).        *)

EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS
    Vals, MaxKey, MaxNode, MaxOccupancy,
    READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT, ADD_TO_LEAF,
    SPLIT_LEAF, SPLIT_INNER, SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF

VARIABLES
    V9, V4, V5, V2, V6, V12, V3, V11, V7, V1, V8, V10

----------------------------------------------------------------------------
(* Generic helpers *)

Min(S) == CHOOSE x \in S : \A y \in S : x <= y
Max(S) == CHOOSE x \in S : \A y \in S : x >= y

(* O20(n): consecutive integers through n. *)
O20(n) == 1..n

(* O5: node ids.  O7: keys. *)
O5 == O20(MaxNode)
O7 == O20(MaxKey)

(* O17: the absent/NIL sentinel.  Reuses the READY control-state atom as
   a distinct model value so that comparisons against integer-typed
   fields (node/key domains) never mix an integer with a string, which
   TLC cannot evaluate. *)
O17 == READY

(* O15: the missing-value sentinel returned by a failed get. *)
O15 == "MISSING"

(* O13: the tags returned by insert/update. *)
O13 == {"ok", "error"}

(* O6: the domain of a get response. *)
O6 == Vals \cup {O15}

(* O12: the control states of the outstanding-request phase. *)
O12 == {READY, GET_VALUE, FIND_LEAF_TO_ADD, WHICH_TO_SPLIT, ADD_TO_LEAF,
         SPLIT_LEAF, SPLIT_INNER, SPLIT_ROOT_LEAF, SPLIT_ROOT_INNER, UPDATE_LEAF}

(* O14: the domain of the outstanding request's result field. *)
O14 == O6 \cup O13 \cup {O17}

(* O18: a fresh empty value row. *)
O18 == [k \in O7 |-> O17]

(* O11: the full state tuple. *)
O11 == <<V1, V2, V3, V4, V5, V6, V7, V8, V9, V10, V11, V12>>

(* O1(node): is node a leaf. *)
O1(node) == V4[node] = "leaf"

(* O3: the set of inner nodes. *)
O3 == {n \in O5 : V4[n] = "inner"}

(* O2(node, key): the single-step routing choice for key at node --
   the child under the least separator strictly greater than key, or
   the rightmost child when no such separator exists. *)
O2(node, key) ==
    LET above == {k \in V5[node] : k > key}
    IN  IF above = {} THEN V6[node] ELSE V2[node][Min(above)]

(* O4(node, key): the leaf reached by repeatedly routing key from node. *)
RECURSIVE O4(_, _)
O4(node, key) == IF O1(node) THEN node ELSE O4(O2(node, key), key)

(* O8(node): node currently holds the maximum number of keys. *)
O8(node) == Cardinality(V5[node]) = MaxOccupancy

(* O9(node): node is the current root. *)
O9(node) == node = V9

(* O10: the set of free nodes (empty leaves). *)
O10 == {n \in O5 : V4[n] = "leaf" /\ V5[n] = {}}

(* O19(node): the unique parent of node (node must not be the root). *)
O19(node) ==
    CHOOSE p \in O5 : V4[p] = "inner" /\
                      ((\E k \in V5[p] : V2[p][k] = node) \/ V6[p] = node)

(* O16(xs): the last element of sequence xs. *)
O16(xs) == xs[Len(xs)]

(* O21(keys): the lower-biased median pivot of a nonempty key set. *)
O21(keys) == CHOOSE k \in keys : Cardinality({j \in keys : j < k}) = (Cardinality(keys) \div 2)

(* Bottom-up chain of full nodes from n up to (and possibly stopping
   below) the root, climbing while the parent is also full. *)
RECURSIVE ClimbFull(_)
ClimbFull(n) == IF O9(n) THEN <<n>>
                ELSE IF O8(O19(n)) THEN <<n>> \o ClimbFull(O19(n))
                ELSE <<n>>

(* The maximum / minimum key reachable in the subtree rooted at n. *)
RECURSIVE TreeMax(_)
TreeMax(n) == IF O1(n) THEN (IF V5[n] = {} THEN O17 ELSE Max(V5[n]))
              ELSE TreeMax(V6[n])

RECURSIVE TreeMin(_)
TreeMin(n) == IF O1(n) THEN (IF V5[n] = {} THEN O17 ELSE Min(V5[n]))
              ELSE IF V5[n] = {} THEN TreeMin(V6[n])
                                  ELSE TreeMin(V2[n][Min(V5[n])])

----------------------------------------------------------------------------
(* Init *)

Init ==
    /\ V9 = 1
    /\ V4 = [n \in O5 |-> "leaf"]
    /\ V5 = [n \in O5 |-> {}]
    /\ V2 = [n \in O5 |-> [k \in O7 |-> O17]]
    /\ V6 = [n \in O5 |-> O17]
    /\ V12 = [n \in O5 |-> O18]
    /\ V3 = O17
    /\ V11 = <<>>
    /\ V7 = READY
    /\ V1 = O17
    /\ V8 = O17
    /\ V10 = O17

----------------------------------------------------------------------------
(* Actions *)

A3(key) ==
    /\ V7 = READY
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
       IN  V10' = IF V1 \in V5[leaf] THEN V12[leaf][V1] ELSE O15
    /\ V7' = READY
    /\ V1' = O17
    /\ V3' = O17
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V8>>

A10(key, val) ==
    /\ V7 = READY
    /\ V7' = UPDATE_LEAF
    /\ V1' = key
    /\ V8' = val
    /\ V10' = O17
    /\ V3' = O4(V9, key)
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12>>

A9 ==
    /\ V7 = UPDATE_LEAF
    /\ LET leaf == V3
           key == V1
           val == V8
           exists == key \in V5[leaf]
       IN  /\ V12' = IF exists THEN [V12 EXCEPT ![leaf][key] = val] ELSE V12
           /\ V10' = IF exists THEN "ok" ELSE "error"
    /\ V7' = READY
    /\ V1' = O17
    /\ V8' = O17
    /\ V3' = O17
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6>>

A5(key, val) ==
    /\ V7 = READY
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
       IN  /\ V3' = leaf
           /\ IF Cardinality(V5[leaf]) < MaxOccupancy
              THEN /\ V7' = ADD_TO_LEAF
                   /\ V11' = <<>>
              ELSE /\ V7' = WHICH_TO_SPLIT
                   /\ V11' = <<leaf>>
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V1, V8, V10>>

A11 ==
    /\ V7 = WHICH_TO_SPLIT
    /\ LET chain == ClimbFull(V3)
           top == O16(chain)
       IN  /\ V11' = chain
           /\ V7' = IF O9(top) /\ V4[top] = "leaf" THEN SPLIT_ROOT_LEAF
                    ELSE IF O9(top) /\ V4[top] = "inner" THEN SPLIT_ROOT_INNER
                    ELSE IF V4[top] = "leaf" THEN SPLIT_LEAF
                    ELSE SPLIT_INNER
    /\ UNCHANGED <<V9, V4, V5, V2, V6, V12, V3, V1, V8, V10>>

A6 ==
    /\ V7 = SPLIT_LEAF
    /\ Cardinality(O10) >= 2
    /\ LET leaf == V3
           keys == V5[leaf]
           pivot == O21(keys)
           lowerKeys == {k \in keys : k < pivot}
           upperKeys == {k \in keys : k >= pivot}
           sibling == CHOOSE m \in O10 : TRUE
           parent == O19(leaf)
           wasRightmost == V6[parent] = leaf
           sepKey == IF wasRightmost THEN O17
                     ELSE CHOOSE k \in V5[parent] : V2[parent][k] = leaf
           newV2Row == IF wasRightmost
                       THEN [V2[parent] EXCEPT ![pivot] = leaf]
                       ELSE [V2[parent] EXCEPT ![pivot] = leaf, ![sepKey] = sibling]
           newV6Val == IF wasRightmost THEN sibling ELSE V6[parent]
       IN  /\ V5' = [V5 EXCEPT ![leaf] = lowerKeys, ![sibling] = upperKeys,
                              ![parent] = @ \cup {pivot}]
           /\ V2' = [V2 EXCEPT ![parent] = newV2Row]
           /\ V6' = [V6 EXCEPT ![parent] = newV6Val]
           /\ V12' = [V12 EXCEPT
                       ![leaf] = [k \in O7 |-> IF k \in lowerKeys THEN V12[leaf][k] ELSE O17],
                       ![sibling] = [k \in O7 |-> IF k \in upperKeys THEN V12[leaf][k] ELSE O17]]
           /\ V3' = IF V1 < pivot THEN leaf ELSE sibling
    /\ V7' = ADD_TO_LEAF
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V1, V8, V10>>

A8 ==
    /\ V7 = SPLIT_ROOT_LEAF
    /\ Cardinality(O10) >= 3
    /\ LET root == V9
           keys == V5[root]
           pivot == O21(keys)
           lowerKeys == {k \in keys : k < pivot}
           upperKeys == {k \in keys : k >= pivot}
           l == CHOOSE m \in O10 : TRUE
           r == CHOOSE m \in (O10 \ {l}) : TRUE
       IN  /\ V4' = [V4 EXCEPT ![root] = "inner"]
           /\ V5' = [V5 EXCEPT ![root] = {pivot}, ![l] = lowerKeys, ![r] = upperKeys]
           /\ V2' = [V2 EXCEPT ![root] = [@ EXCEPT ![pivot] = l]]
           /\ V6' = [V6 EXCEPT ![root] = r]
           /\ V12' = [V12 EXCEPT
                       ![root] = O18,
                       ![l] = [k \in O7 |-> IF k \in lowerKeys THEN V12[root][k] ELSE O17],
                       ![r] = [k \in O7 |-> IF k \in upperKeys THEN V12[root][k] ELSE O17]]
           /\ V3' = IF V1 < pivot THEN l ELSE r
    /\ V7' = ADD_TO_LEAF
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V1, V8, V10>>

A7 ==
    /\ V7 = SPLIT_ROOT_INNER
    /\ Cardinality(O10) >= 3
    /\ LET root == V9
           seps == V5[root]
           pivot == O21(seps)
           lowerSeps == {k \in seps : k < pivot}
           upperSeps == {k \in seps : k > pivot}
           l == CHOOSE m \in O10 : TRUE
           r == CHOOSE m \in (O10 \ {l}) : TRUE
       IN  /\ V4' = [V4 EXCEPT ![l] = "inner", ![r] = "inner"]
           /\ V5' = [V5 EXCEPT ![root] = {pivot}, ![l] = lowerSeps, ![r] = upperSeps]
           /\ V2' = [V2 EXCEPT ![root] = [@ EXCEPT ![pivot] = l],
                               ![l] = [k \in O7 |-> IF k \in lowerSeps THEN V2[root][k] ELSE O17],
                               ![r] = [k \in O7 |-> IF k \in upperSeps THEN V2[root][k] ELSE O17]]
           /\ V6' = [V6 EXCEPT ![root] = r, ![l] = V2[root][pivot], ![r] = V6[root]]
    /\ V7' = WHICH_TO_SPLIT
    /\ UNCHANGED <<V9, V1, V8, V10, V3, V11, V12>>

A1 ==
    /\ V7 = ADD_TO_LEAF
    /\ LET leaf == V3
           key == V1
           val == V8
           dup == key \in V5[leaf]
       IN  /\ V5' = IF dup THEN V5 ELSE [V5 EXCEPT ![leaf] = @ \cup {key}]
           /\ V12' = IF dup THEN V12 ELSE [V12 EXCEPT ![leaf][key] = val]
           /\ V10' = IF dup THEN "error" ELSE "ok"
    /\ V7' = READY
    /\ V1' = O17
    /\ V8' = O17
    /\ V3' = O17
    /\ V11' = <<>>
    /\ UNCHANGED <<V9, V4, V2, V6>>

----------------------------------------------------------------------------
(* Next / Spec *)

Next ==
    \/ \E key \in O7 : A3(key)
    \/ A4
    \/ \E key \in O7, val \in Vals : A5(key, val)
    \/ A2
    \/ A11
    \/ A1
    \/ A6
    \/ A8
    \/ A7
    \/ \E key \in O7, val \in Vals : A10(key, val)
    \/ A9

Spec == Init /\ [][Next]_O11 /\ WF_O11(\E key \in O7 : A3(key))

----------------------------------------------------------------------------
(* Properties *)

(* O23: domain / type-correctness invariant. *)
O23 ==
    /\ V9 \in O5
    /\ DOMAIN V4 = O5
    /\ \A n \in O5 : V4[n] \in {"leaf", "inner"}
    /\ DOMAIN V5 = O5
    /\ \A n \in O5 : V5[n] \subseteq O7
    /\ DOMAIN V2 = O5
    /\ \A n \in O5 : DOMAIN V2[n] = O7 /\ \A k \in O7 : (V2[n][k] = O17 \/ V2[n][k] \in O5)
    /\ DOMAIN V6 = O5
    /\ \A n \in O5 : (V6[n] = O17 \/ V6[n] \in O5)
    /\ DOMAIN V12 = O5
    /\ \A n \in O5 : DOMAIN V12[n] = O7 /\ \A k \in O7 : (V12[n][k] = O17 \/ V12[n][k] \in Vals)
    /\ (V3 = O17 \/ V3 \in O5)
    /\ V11 \in Seq(O5)
    /\ V7 \in O12
    /\ (V1 = O17 \/ V1 \in O7)
    /\ (V8 = O17 \/ V8 \in Vals)
    /\ V10 \in O14

(* O22: tree well-formedness, sufficient for projecting leaf contents to
   the abstract key-value-store behavior. *)
O22 ==
    /\ \A n \in O5 : (V4[n] = "inner") => (V6[n] # O17 /\ V6[n] \in O5)
    /\ \A n \in O5 : (V4[n] = "leaf") => V6[n] = O17
    /\ \A n \in O5 : (V4[n] = "leaf") => (\A k \in O7 : V2[n][k] = O17)
    /\ \A n \in O5 : (V4[n] = "inner") => (\A k \in O7 : V12[n][k] = O17)
    /\ \A n1, n2 \in O5 : (n1 # n2 /\ O1(n1) /\ O1(n2)) => (V5[n1] \cap V5[n2] = {})
    /\ \A n \in O3 :
         /\ \A k \in V5[n] :
              LET below == {j \in V5[n] : j < k}
                  child == V2[n][k]
              IN  /\ (TreeMax(child) = O17 \/ TreeMax(child) < k)
                  /\ (below = {} \/ TreeMin(child) = O17 \/ TreeMin(child) >= Max(below))
         /\ (V5[n] = {} \/ TreeMin(V6[n]) = O17 \/ TreeMin(V6[n]) >= Max(V5[n]))
    /\ O10 # {}
    /\ [k \in O7 |->
         IF \E n \in O5 : O1(n) /\ k \in V5[n]
         THEN V12[CHOOSE n \in O5 : O1(n) /\ k \in V5[n]][k]
         ELSE O15] \in [O7 -> (Vals \cup {O15})]

============================================================================
