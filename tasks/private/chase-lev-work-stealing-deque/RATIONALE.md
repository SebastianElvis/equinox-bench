# Chase–Lev dynamic circular work-stealing deque

## Summary

One owner pushes and pops at the bottom of a bounded dynamic circular deque,
while multiple thieves race to steal from the top. Push publication is split
from the slot write, thieves snapshot top and bottom before reading, and owner
and thief compete through top on the final item.

## Why selected

This is a canonical and deceptively difficult shared-memory algorithm from the
work-stealing literature. A model can look like a plausible deque and preserve
type correctness while still publishing before writing, returning the last
item twice, accepting stale thief observations, using the wrong circular
index, clearing a live item during wraparound, or changing logical positions
during growth. These are behavioral distinctions that exercise NL-to-TLA+
formalization much more strongly than syntax or invariant-only tasks.

## Key semantic discriminators

Only the owner accesses the bottom; thieves access top. Bottom-slot writes
precede publication. A thief's CAS is tied to its saved top. Multi-item owner
pops are classified from the owner's saved top and saved decremented bottom
and do not CAS top—even if thieves subsequently remove every older item.
The single observed final item is claimed through top and bottom is normalized
after either outcome. Logical counters do not wrap even
though physical slot addresses do. Growth preserves logical indices and live
contents, and stale non-live cells remain observable but irrelevant.

## Provenance

The lineage is the dynamic circular work-stealing deque of David Chase and
Yossi Lev, published at SPAA 2005. The paper presents a dynamically resizable
circular array and the asymmetric `pushBottom`, `popBottom`, and `steal`
operations. The task is a newly authored, finite, sequentially consistent
behavioral abstraction. It preserves the split publication, saved observations,
last-item CAS race, monotone logical counters, circular addressing, and growth
semantics; it intentionally abstracts allocation, memory reclamation, machine
integer overflow, and Java memory-model details.

The primary paper is copyrighted by its authors/ACM. No paper text or source
code is redistributed in the task. The new prompt and curation text follow the
benchmark CC BY 4.0 policy; the independently authored oracle and evaluator
modules follow its Apache-2.0 policy.

## References

- [Chase and Lev, “Dynamic Circular Work-Stealing Deque,” SPAA 2005 (primary author PDF)](https://www.dre.vanderbilt.edu/~schmidt/PDF/work-stealing-dequeue.pdf)
- [ACM DOI: 10.1145/1073970.1073974](https://doi.org/10.1145/1073970.1073974)
- [DBLP venue record](https://dblp.org/rec/conf/spaa/ChaseL05)
- [Crossref bibliographic record](https://api.crossref.org/works/10.1145/1073970.1073974)
