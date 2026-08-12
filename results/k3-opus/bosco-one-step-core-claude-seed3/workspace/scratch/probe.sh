#!/bin/zsh
cd /private/var/folders/hy/qgzrbzrj3d39rkw3hd0xgq5c0000gn/T/tlabench-agent-e3hb57lf/workspace/scratch
for inv in NoD0 NoD1 NoU0 NoU1 NoUnd0Case NoUnd1Case NoUndecidedCase NoNeitherCase NoCrossAdopt NotBothDecide NoMix NoEquivocation; do
  printf 'CONSTANTS\n N = %s\n T = %s\n F = %s\nSPECIFICATION Spec\nINVARIANT %s\nCHECK_DEADLOCK FALSE\n' "$1" "$2" "$3" "$inv" > p.cfg
  out=$(java -XX:+UseParallelGC -Xmx6g -cp ../tools/tla2tools.jar tlc2.TLC -cleanup -workers 8 -config p.cfg Probe 2>&1)
  if print -r -- "$out" | grep -q "is violated"; then
    print "N=$1 T=$2 F=$3 $inv : REACHABLE (invariant violated)"
  elif print -r -- "$out" | grep -q "No error has been found"; then
    print "N=$1 T=$2 F=$3 $inv : not reachable"
  else
    print "N=$1 T=$2 F=$3 $inv : ERROR"
    print -r -- "$out" | tail -5
  fi
done
