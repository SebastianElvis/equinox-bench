# Neutralized epoch reclamation with recovery incarnations

## Summary

This expert task asks an agent to formalize a finite abstraction of
fault-tolerant distributed epoch-based reclamation. It combines private
per-thread epoch bags with neutralization, crash-stop behavior, recovery
incarnations, paired announcements, and delayed reclamation.

## Why selected

Memory reclamation is a central correctness problem in concurrent algorithms,
and DEBRA+ is a particularly demanding NL-to-TLA+ target: the core safety
argument spans operation-local pointers, global epochs, asynchronous signals,
stalled threads, and restart semantics. A model that merely resembles ordinary
epoch-based reclamation is insufficient. The bounded monotone epoch and
incarnation abstraction also makes the task exhaustively checkable without
erasing the difficult stale-state cases.

## Key semantic discriminators

- Retirement does not revoke pointers already held by another active thread.
- A neutralization request does not clear pointers; signal delivery does.
- Epoch readiness depends on an epoch/incarnation pair, preventing a stale
  pre-recovery announcement from being reused.
- Recovering threads block epoch advance, while crash-stopped threads do not.
- Reclamation requires two numeric epoch advances, the correct private bag,
  and absence of every held pointer.
- Epoch and incarnation counters are monotone and bounded, never modular.
- Retirement ownership and stamps survive reclamation.

## Provenance

The lineage is Trevor Brown's DEBRA/DEBRA+ work. The primary paper introduces
private three-epoch limbo bags, operation entry/exit announcements, and
signal-based neutralization for fault tolerance. The author also publishes an
implementation landing page for the Record Manager and DEBRA variants.

The linked implementation repository was not sufficiently available and
licensed for redistribution during curation, and no executable TLA+ artifact
was found. The benchmark oracle is therefore honestly classified as
`new_oracle`, not `artifact_backed`; the paper and implementation description
ground the fact sheet, while the finite transition system is newly authored
and independently machine checked.

## References

- Trevor Brown, *Reclaiming Memory for Lock-Free Data Structures: There Has
  to Be a Better Way*, arXiv:1712.01044:
  https://arxiv.org/abs/1712.01044
- Author-hosted full paper:
  https://www.cs.toronto.edu/~tabrown/debra/fullpaper.pdf
- Author's implementation and Record Manager documentation:
  https://www.cs.toronto.edu/~tabrown/debra/impl.htm
- Archived implementation index referenced by the author:
  https://bitbucket.org/trbot86/setbench/src/master/common/recordmgr/
