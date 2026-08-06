---------------------------- MODULE ObjectProcessing2_mc ---------------------
(***************************************************************************)
(* A model module for the pinned ObjectProcessing2 specification.         *)
(*                                                                         *)
(* The pinned configuration overrides IsDenumerableSet with IsFiniteSet.   *)
(* TLC resolves that name in the scope of the specification, and no module *)
(* that ObjectProcessing2 extends brings FiniteSets into scope.           *)
(* This module adds only that import. It states no constant, no variable,  *)
(* and no action, so it changes no behavior of the pinned source.          *)
(***************************************************************************)
EXTENDS FiniteSets, ObjectProcessing2

===============================================================================
