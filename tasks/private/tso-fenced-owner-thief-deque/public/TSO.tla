-------------------------------- MODULE TSO --------------------------------
EXTENDS Naturals, Sequences

SlotWrite(items, none, indices) ==
  [kind : {"slot"}, index : indices, itemValue : items, natValue : {0}]

BottomWrite(items, none, indices, bound) ==
  [kind : {"bottom"}, index : {0}, itemValue : {none}, natValue : 0..bound]

Write(items, none, indices, bound) ==
  SlotWrite(items, none, indices) \cup BottomWrite(items, none, indices, bound)

SlotRecord(i, value) ==
  [kind |-> "slot", index |-> i, itemValue |-> value, natValue |-> 0]

BottomRecord(n, none) ==
  [kind |-> "bottom", index |-> 0, itemValue |-> none, natValue |-> n]

=============================================================================
