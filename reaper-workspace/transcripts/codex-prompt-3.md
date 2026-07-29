Third round. You proposed "Option A-plus": publish the method + evaluator + six-task pilot, gated on (1) bidirectional identity records for the six scored tasks and (2) all six expert submissions passing the evaluator with zero false rejects.

I scoped check 1 against the code and the committed records. It is worse than either of us assumed. These are verified facts, not estimates:

FACT 1. Two of the six scored tasks have NO golden spec committed at all: readers-writers-fifo and ring-credit-termination have no evaluator/golden/ directory. They are the only two evaluator packages in the dataset without one. Their evaluators work by extending the CANDIDATE's own Solution module with hidden predicates, plus trace datasets and retained mutants. There is no second transition system, so a bidirectional identity record between "the golden spec" and source is not merely missing — it is undefined for those two tasks.

FACT 2. Both of those two packages nevertheless carry a `golden_digest: sha256:...` field in checks.yaml naming a file that is not committed. Nothing in the evaluation system reads that field. It is an unverifiable claim sitting in a record.

FACT 3. For the other four scored tasks the golden spec exists, but the evaluation system cannot relate it to source. The wrapper renderer emits identity substitutions only (`name <- name`); there is no per-module rename. Three of the four goldens rename constants or variables, or add constants the source root does not declare, or split one source record variable into three. Also, a explicit-error check ("ambiguous reachable state-variable declarations") fires for five of the six source roots before any model checking, because those roots are refinement specs that INSTANCE an abstract module.

FACT 4. Nothing in the repository produces the identity.yaml envelope that the property derivation reads. The 20 existing `behavior_validation: satisfied` records were each produced by a DIFFERENT bespoke task-local probe: I count 20 distinct `probe_version` strings, e.g. "task-local-cactus-exact-config-v2", "declared-interface-poison-pill-exact-config-v2", "voteproof-infix-v1". No single reproducible command exists.

FACT 5. Every one of those 20 records asserts `requires_verified_header_only_rename: true`. The "wrapper" they validated was the source file with only its module header renamed. So the dataset contains 20 machine-checked proofs that "source is equivalent to source with a renamed header" — and ZERO records proving that a hand-written golden spec preserves its source transition system. Those 20 tasks also have no evaluator package, so the sets are disjoint.

Net: the claim "the golden spec preserves the pinned source transition system" has no machine-checked support anywhere in this repository, and for two scored tasks the claim is not even well-formed.

QUESTIONS. Be decisive and specific.

1. Does this sink Option A-plus? If check 1 cannot be closed for 5 of 6 tasks within the paper's schedule, what is the honest paper?
2. The evaluator actually implements TWO different scoring mechanisms: (a) bidirectional refinement between candidate and golden after observable projection, for the four tasks with a golden; (b) hidden predicates + audited trace datasets + retained mutants over the candidate's own module, for the two without. Is that a defensible design to present, or a defect to fix before publishing? Note that (b) is closer to property-based testing and does not need a reference implementation at all.
3. If I present (b) as a deliberate design point rather than a gap, what evidence must accompany it? Specifically: what does the retained-mutant audit actually establish about the discriminating power of a hidden-predicate evaluator, and is 12-14 mutants per task enough to claim it?
4. Given FACT 5, what exactly may the paper claim about source preservation? Draft the strongest sentence that the records actually support, and the sentence I must NOT write.
5. Is the 20-bespoke-probe situation a reproducibility defect that a reviewer would catch, and does it need one general command before submission, or is it acceptable to report the records as-is with their probe versions disclosed?
6. Should the two goldenless tasks be dropped from the scored set, reducing the headline to four tasks? Weigh that against your earlier point that six is already too few.

Under 900 words. No code. Do not edit files.
