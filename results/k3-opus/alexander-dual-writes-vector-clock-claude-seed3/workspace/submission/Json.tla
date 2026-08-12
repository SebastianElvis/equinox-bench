----------------------------------- MODULE Json -----------------------------------
(***************************************************************************)
(* A small local Json module supplying the trace representation used by    *)
(* the specification.  `ToJson' serialises a function (a vector clock) as  *)
(* a JSON object whose keys are the hosts and whose values are the clock   *)
(* components.                                                             *)
(***************************************************************************)
EXTENDS Naturals, Sequences, TLC

RECURSIVE JsonFields(_, _)
JsonFields(f, D) ==
  IF D = {}
  THEN ""
  ELSE LET k    == CHOOSE e \in D : TRUE
           rest == JsonFields(f, D \ {k})
           head == "\"" \o ToString(k) \o "\":" \o ToString(f[k])
       IN IF rest = "" THEN head ELSE head \o "," \o rest

ToJson(value) == "{" \o JsonFields(value, DOMAIN value) \o "}"

====================================================================================
