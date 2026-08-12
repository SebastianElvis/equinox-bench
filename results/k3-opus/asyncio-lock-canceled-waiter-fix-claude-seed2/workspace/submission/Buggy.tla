---------------------------- MODULE Buggy ----------------------------
(***************************************************************************)
(* Retired scratch module.  It briefly held the pre-fix acquisition guard   *)
(* (which requires an empty waiter sequence) so that TLC could confirm that *)
(* the liveness properties of `Solution' really do catch the stale-waiter   *)
(* deadlock; they do.  Nothing here contributes to the submitted model.     *)
(***************************************************************************)
======================================================================
