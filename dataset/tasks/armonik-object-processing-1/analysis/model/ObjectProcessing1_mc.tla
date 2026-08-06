---------------------------- MODULE ObjectProcessing1_mc ----------------------
(***************************************************************************)
(* A model module for the pinned ObjectProcessing1 specification.          *)
(*                                                                         *)
(* The pinned configuration overrides IsDenumerableSet with IsFiniteSet.   *)
(* TLC resolves that name in the scope of the specification, and no module *)
(* that ObjectProcessing1 extends brings FiniteSets into scope. This       *)
(* module adds only that import. It states no constant, no variable, and   *)
(* no action, so it changes no behavior of the pinned source.              *)
(***************************************************************************)
EXTENDS FiniteSets, ObjectProcessing1

===============================================================================
