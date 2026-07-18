# Literature Review: AI Agents That Write TLA+ Specifications

## Landscape summary

The closest predecessors divide into four families. First, **direct
natural-language-to-TLA+ generation** evaluates whether a model can emit a
parseable and model-checkable module. The 205-spec FormaLLM study is the main
baseline, and TLA-Prover extends it with task-specific training and a simple
mutation-based anti-tautology check. Second, **real-system modeling** begins from
source code, documentation, and traces. SysMoBench is the most relevant example:
it evaluates generated TLA+ against execution traces and hidden invariants,
rather than only checking that TLC accepts the artifact. Third,
**program-specification benchmarks** in Dafny, JML, Lean, Rocq, and OS-specific
DSLs provide stronger tests of completeness, composition, and non-vacuity.
Fourth, **NL-to-temporal-logic work** contributes explicit treatment of
ambiguity, out-of-distribution generalization, and distinguishing traces.

The central benchmark-design problem is not TLA+ syntax. It is determining
whether a generated state machine captures the intended behaviors while
excluding unintended ones. A SANY pass only establishes grammatical validity.
A TLC pass establishes internal consistency for a particular configuration and
set of checked properties; it does not by itself establish correspondence to
the natural-language requirement or implementation. Even mutation sensitivity
of one invariant only rules out a narrow tautology class. The strongest
evaluation designs therefore combine positive behaviors, negative behaviors,
bug-injected variants, trace conformance, non-vacuity checks, and hidden
properties.

## Same-goal works

| Work | Venue/status | Scale | Evaluation signal | Key result or lesson | Relation to a hard TLA+ agent benchmark |
|---|---|---:|---|---|---|
| [Can LLMs Write Correct TLA+ Specifications?](https://arxiv.org/abs/2606.05792) | Preprint, 2026 | 205 collected specs; 26 usable test specs | SANY, TLC, text similarity | Best proprietary baseline in the paper was GPT-5 at 7/26 TLC passes under few-shot prompting; progressive prompting was necessary for open-weight TLC success. | Direct baseline and reusable corpus, but TLC success is mislabeled as semantic faithfulness because intent equivalence is not established. |
| [TLA-Prover](https://arxiv.org/abs/2606.06133) | Preprint, 2026 | 30 held-out tasks | Parse, warnings, TLC, invariant mutation | 30% pass@1 at “Diamond”; best-of-8 37%. Authors acknowledge nontrivial but meaningless invariants remain possible. | Useful anti-reward-hacking baseline. A new benchmark must go beyond local invariant mutation. |
| [SysMoBench](https://arxiv.org/abs/2509.23130) | ICLR 2026 | 11 real system artifacts | Syntax, runtime coverage, implementation-trace conformance, hidden invariants | Simple Spinlock tasks are easy; Etcd Raft conformance is very low for direct agents. A later specialized Specula agent reaches full current-benchmark scores, indicating saturation. | Best architectural template, but needs more systems, private tests, stronger negative traces, and non-saturated tasks. |
| [Model-Bench](https://arxiv.org/abs/2604.01851) | Preprint / withdrawn submission, 2026 | 400 Python programs | TLC runnability and state-set similarity | Best few-shot model reached 51.75% runnable@1 and 49.55% similarity. | Shows scalable code-to-TLA+ task generation, but its value-only state matching can conflate unrelated variables and is not a robust semantic oracle. |
| [FM-Bench](https://aclanthology.org/2025.acl-long.1310/) | ACL 2025 | 905 held-out proofs, including 57 TLA+ proofs and 118 TLA+ segments | Compilation/proof verification and task metrics | Provides multi-language instruction-following tasks and training data. | Useful for syntax and proof fragments, less suitable for full state-machine intent alignment. |
| [Formal Specifications from Natural Language](https://arxiv.org/abs/2206.01962) | ICLR 2023 submission | Regex, FOL, LTL datasets | Exact and semantic generalization tests | Difficulty grows with target formalism; tests generalization to renamed variables and paraphrased operators. | Supports creating controlled OOD splits and lexical-renaming tests for TLA+. |
| [ARTEMIS](https://doi.org/10.1145/3744916.3787815) | ICSE 2026 | Five real requirements sets; 218 requirements | Multiple plausible specs and balanced distinguishing traces | 1.57× higher translation accuracy and up to 10.83× less manual validation effort than baselines. | Strong method for handling ambiguous requirements and generating hidden traces that separate plausible candidate semantics. |

## Same-approach works and benchmarks

| Benchmark/work | Venue/status | Core task | Evaluation idea to borrow |
|---|---|---|---|
| [OSVBench](https://arxiv.org/abs/2504.20964) | AAAI 2026 | Generate 245 kernel state-machine specs from 20K–30K-token contexts. | Compare verifier outcomes induced by the generated spec and oracle spec across multiple correct and bug-injected kernel versions. |
| [DafnyCOMP](https://arxiv.org/abs/2509.23061) | ICLR 2026 | Generate annotations for 300 programs composed from 2–5 functions. | Make correctness cross component boundaries; best model reached only 7% verification at pass@8 in the original study. |
| [FormalBench](https://aclanthology.org/2025.acl-long.1068/) | ACL 2025 | Infer JML specs for 700 base and 6,219 transformed Java programs. | Separate consistency (deductive verification) from completeness (mutant-killing rate), and test robustness under semantics-preserving transformations. |
| [Evaluating LLM-driven User-Intent Formalization](https://arxiv.org/abs/2406.09757) | FMCAD 2024 | Judge Dafny specs against informal user intent. | Symbolically test specs when dynamic execution is inadequate for quantified or ghost-state properties. |
| [COINS](https://openreview.net/forum?id=41zGzIEpQd) | ICML 2026 | Generate Rocq specs for 164 HumanEval tasks. | Prove positive cases and attempt to prove mutation-derived negative cases; do not equate proof-search failure with spec incorrectness. |
| [CLEVER](https://arxiv.org/abs/2505.13938) | AI4Math@ICML 2025 / preprint | Generate a Lean spec equivalent to a hidden human spec, then verified code. | Hand-curate specs to avoid implementation leakage and vacuous solutions; require bidirectional semantic certification. |
| [DafnyBench](https://arxiv.org/abs/2406.08467) | TMLR 2025 | Fill annotations/proof hints in 782 programs. | Measure iterative verifier-feedback repair and difficulty versus required annotation volume. |
| [SpecGen](https://doi.org/10.1109/ICSE55347.2025.00129) | ICSE 2025 | Generate JML-like specs for 385 Java programs. | Mutate candidate specs and use verification feedback to search locally; useful as an agent baseline, not a sufficient evaluator. |
| [Automatic Generation of Formal Specification and Verification Annotations Using LLMs and Test Oracles](https://arxiv.org/abs/2601.12845) | Preprint, 2026 | Generate Dafny annotations for TESTDAFNY110 with verifier repair and statically checked test assertions. | Test assertions can act as semantic oracles, but 98.2% repair@8 on 110 mostly compact programs signals low remaining discriminative headroom. |
| [VeriAct](https://arxiv.org/abs/2604.00280) | Preprint, 2026 | Agentically generate JML specifications on SpecGenBench and FormalBench. | Its Spec-Harness uses symbolic queries to score pre/postcondition correctness and completeness independently; verifier-accepted outputs often fail this stronger standard. |
| [SpecSyn](https://arxiv.org/abs/2604.21570) | Preprint, 2026 | Generate ACSL specifications for 50 real C files and apply them to 1,365 verification targets. | Use semantically non-equivalent code mutants and variant discrimination to measure and refine specification strength. |
| [Talk is Cheap, Logic is Hard](https://arxiv.org/abs/2603.17193) | Preprint, 2026 | Formalize program postconditions. | A strong test suite with negative behaviors is more discriminative than syntax or a few positive examples. |
| [NL2TL](https://arxiv.org/abs/2305.07766) | Technical report, 2023 | Translate NL to temporal logic using 28K pairs. | Lift atomic propositions to test logical-structure generalization separately from domain vocabulary. |
| [Lang2LTL](https://arxiv.org/abs/2302.11649) | CoRL 2023 | Ground navigation commands into LTL in unseen environments. | Report several explicit OOD generalization modes rather than one random split. |
| [Guiding LLM Temporal Logic Generation](https://arxiv.org/abs/2406.07400) | Technical report, 2024 | Generate reactive-synthesis temporal specifications. | Separate control logic from data operations to diagnose which abstraction layer fails. |

## Critical findings

1. **Parser and model-checker success are necessary but weak.** They catch
   malformed or internally inconsistent artifacts, not intent mismatch,
   under-specification, over-specification, or wrong abstraction boundaries.
2. **Positive traces alone reward over-permissive specs.** A spec that accepts
   every implementation trace can score perfectly. Negative traces and
   bug-injected variants are mandatory.
3. **Invariant checks alone can reward under-modeled transition systems.** If
   the generated behavior omits difficult executions, safety properties become
   easier to satisfy. Reachability/coverage and conformance must be co-scored.
4. **Local mutation is not enough.** TLA-Prover’s Diamond tier catches
   `TypeOK == TRUE`, but the paper explicitly notes that nontrivial yet
   meaningless invariants can still pass.
5. **Composition creates a genuine difficulty cliff.** DafnyCOMP’s original
   best result was 7% at pass@8 despite roughly 99% syntax success.
6. **Liveness is a distinct hard axis.** SysMoBench reports substantially more
   liveness than safety violations; TLA+ tasks should hide fairness-sensitive
   lasso traces and adversarial schedules.
7. **Public static corpora saturate.** SysMoBench is structurally strong, but a
   specialized agent now reports full scores on its current tasks. A new
   benchmark needs held-out artifacts and rotating/private semantic tests.

## Recommended benchmark: TLA-AgentBench

### Task unit

Each task should be a hermetic repository snapshot containing a real or
realistically generated concurrent/distributed component:

- source code and tests;
- design notes, API contracts, issue history, or an RFC;
- a bounded tool environment with SANY, TLC, and optionally Apalache;
- an explicit modeling goal and required abstraction boundary;
- no reference TLA+ specification;
- private execution traces, system mutants, invariants, and semantic checks.

The agent submits:

- one or more `.tla` modules;
- TLC configuration(s);
- safety and liveness properties;
- an implementation-to-model event/state mapping;
- a machine-readable manifest describing constants, entry modules, and
  expected checks.

### Difficulty tracks

Build approximately 150 tasks so that aggregate accuracy has useful confidence
intervals and individual domains have enough samples:

| Track | Suggested count | Stressor |
|---|---:|---|
| Implementation conformance | 35 | Large repositories, noisy utilities, abstraction from concrete code |
| Compositional systems | 30 | Multiple modules/services and cross-component state relationships |
| Adversarial requirements | 25 | Ambiguity, omissions, conflicting documentation, quantified edge cases |
| Liveness and fairness | 25 | Weak/strong fairness, retries, loss, timeout, starvation, reconfiguration |
| Specification repair | 20 | Subtle over/under-specification, wrong action boundaries, vacuous properties |
| Refinement and evolution | 15 | Match two implementation versions or prove/refute a refinement mapping |

Include 10–15% easy anchor tasks, but compute the headline score over all tasks.
Avoid selecting only tasks that a particular pair of models happened to fail;
that would overfit the benchmark to a transient model generation.

### Hidden semantic evaluation

Use a gated all-or-nothing task pass for the headline score, with diagnostic
partial metrics underneath:

1. **Build:** every required module parses and the declared models load.
2. **Non-vacuity:** `Init` is satisfiable; `Next` produces non-stuttering
   transitions; required actions and antecedents are reachable; state and action
   coverage exceed task-specific floors.
3. **Positive conformance:** the spec accepts private implementation traces
   after applying the submitted mapping.
4. **Negative discrimination:** the spec rejects private near-miss traces and
   traces from seeded faulty implementations.
5. **Bug-version agreement:** across paired good/bad program variants, the
   generated spec induces the same accept/reject vector as the hidden oracle.
6. **Safety:** hidden invariants hold on the correct model and fail on targeted
   model/system mutants where appropriate.
7. **Liveness:** hidden lasso traces and fairness configurations distinguish
   correct progress assumptions from starvation-permitting models.
8. **Robustness:** equivalent renaming, module refactoring, constant changes,
   and larger finite scopes do not reverse the verdict.

Headline task success should require every mandatory gate. Publish the
individual gate scores for diagnosis, but do not average them into a soft score
that lets perfect syntax compensate for semantic failure.

### Agent protocol

- Give agents the same shell, filesystem, documentation snapshot, and tool
  budget.
- Allow iterative SANY/TLC use: the goal is to evaluate agents, not one-shot
  language models.
- Fix wall-clock, token, and tool-call budgets; report all three.
- Evaluate pass@1 from one independent run as the primary result. Report
  pass@3 separately rather than selecting the best of many attempts.
- Pin exact model/API snapshots and record fallback/routing behavior.
- Store complete trajectories for error analysis, while scoring only
  machine-checkable artifacts.
- Use no LLM judge in the correctness path. Expert review may audit benchmark
  construction and a stratified sample of outputs.

### Targeting a frontier score below 40%

The sub-40% target cannot be guaranteed before measurement. Calibrate it with a
private 30–40-task pilot using GPT-5.6 Sol and Claude Fable 5 under realistic
agent harnesses, three independent seeds each. Expand or harden tasks where:

- both models pass due only to public reference-spec retrieval;
- positive conformance passes but negative discrimination fails;
- liveness/fairness is not exercised;
- the agent succeeds without using the verifier or inspecting the system;
- simple template substitution solves the task.

For the released benchmark, aim for an observed best-model pass@1 around
25–30%, leaving statistical headroom below 40%. With 150 binary tasks, the
standard error near 30% is about 3.7 percentage points; this is much more stable
than a 26- or 30-task suite. Preserve the private semantic tests and rotate a
portion of tasks annually to resist contamination and saturation.

## What not to use as the headline metric

- SANY pass rate;
- TLC pass rate alone;
- BLEU, ROUGE, edit distance, or exact match to one reference spec;
- an LLM judge’s semantic score;
- invariant pass fraction without reachability and coverage;
- public execution traces only;
- best-of-many sampling without a fixed inference budget;
- fewer than roughly 100 binary tasks for a long-lived leaderboard.

## Concrete gap

No surveyed benchmark combines all of the following in one TLA+-native agent
evaluation: repository-scale modeling, private positive and negative traces,
bug-injected implementation variants, non-vacuity/coverage checks,
fairness-sensitive liveness tests, compositional multi-module tasks, and a
fixed-budget interactive verifier loop. That combination is the clearest
opportunity for a new benchmark that remains both meaningful and difficult.
