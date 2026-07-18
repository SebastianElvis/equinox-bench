# TSO-fenced owner/thief circular deque

## Summary

This task is a finite TSO semantic variant of a single-owner work-stealing
circular deque. Owner pushes and pops use the bottom index; thieves race on the
top index. Ordinary owner stores pass through a FIFO per-core store buffer,
the owner's bottom-decrement-to-top-load edge uses the one required native
x86 full fence, and the final element is claimed by an atomic top
compare-and-swap.

## Why selected

The sequentially consistent lineage is already difficult, but it hides the
machine-ordering obligations that make real implementations correct. This
variant distinguishes a behaviorally faithful weak-memory specification from
one that merely restates sequential pseudocode. High-value errors include
publishing bottom before the older slot store, reading top before the owner's
decrement drains, inventing unnecessary x86 fences, flushing buffers out of
FIFO order, accepting stale top observations, duplicating the final item, and
declaring progress without buffer-drain fairness. It therefore composes a
nontrivial concurrent data structure with an explicit operational memory
model and is intended as an expert task.

## Key semantic discriminators

The slot and bottom stores may coexist in one buffer, but FIFO drainage
prevents bottom from becoming visible first. The owner decrement must drain
through the native x86 implementation's sole full fence before the owner reads
top. TSO orders the thief's top and bottom loads without a fence. Claims use
the saved top, the final item has exactly one winner, and an immediately empty
owner pop records the exact current top/bottom/absent-item snapshot. Strong
per-buffer flush fairness is separate from weak program-step fairness.

## Provenance

Chase and Lev introduced the dynamic circular single-owner/multiple-thief
deque at SPAA 2005. Lê, Pop, Cohen, and Zappa Nardelli later proved optimized
implementations for relaxed architectures and studied x86 and portable C11
versions at PPoPP 2013. This benchmark uses the fixed-capacity core and a
newly authored finite TSO oracle. It preserves the asymmetric ends, split slot
and bottom publication, fence placement, saved observations, and final-item
CAS race. It abstracts resizing, reclamation, integer overflow, compiler
transformations, and POWER/ARM-specific propagation.

Both papers are copyrighted author/ACM works and are archived solely as
research references. No paper text or implementation code is copied into the
task. The prompt/curation text follows the benchmark CC BY 4.0 policy; the
independently authored oracle, evaluator, and supplied TSO module follow
Apache-2.0.

## References

- [Lê et al., “Correct and Efficient Work-Stealing for Weak Memory Models,” PPoPP 2013 (HAL record and author-deposited PDF)](https://inria.hal.science/hal-00802885)
- [ACM DOI for the PPoPP paper](https://doi.org/10.1145/2442516.2442524)
- [DBLP venue record for the PPoPP paper](https://dblp.org/rec/conf/ppopp/LePCN13)
- [Chase and Lev, “Dynamic Circular Work-Stealing Deque,” SPAA 2005 (primary author PDF)](https://www.dre.vanderbilt.edu/~schmidt/PDF/work-stealing-dequeue.pdf)
- [ACM DOI for the SPAA paper](https://doi.org/10.1145/1073970.1073974)
- [DBLP venue record for the SPAA paper](https://dblp.org/rec/conf/spaa/ChaseL05)

## Archived copies

- `docs/related-work/2013-le-et-al-correct-efficient-work-stealing-weak-memory.pdf`
  — SHA-256 `ad0037f68a17e7e4c0dfc11119e6f3d5c0e9e117fb932fa49841df9286acd3c9`
- `docs/related-work/2005-chase-lev-dynamic-circular-work-stealing-deque.pdf`
  — SHA-256 `ef068cdf3f802f0e4bb12b06de5bf2ada8e5bea3c90379e7e5ea45062fc6bb78`
