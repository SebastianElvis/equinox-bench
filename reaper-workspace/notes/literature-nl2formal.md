# Literature Review: natural language to formal specification

Scope: benchmarks and evaluation criteria that turn a natural-language
description into a formal specification. This review supports the related-work
section and Table 1 of the TLA+-Equiv paper. The earlier `literature.md` in this
directory covers benchmark *figure* design and is a different question.

Every fact below was checked against the paper text, the ACL Anthology, DBLP,
Semantic Scholar, or the released artifact. Facts that could not be confirmed
are marked.

## Landscape Summary

Work that maps natural language to a formal artifact splits by what the
evaluator can decide. Where the target language has a cheap decision procedure,
evaluators check semantic equality against a reference: Hahn et al. decide
regular-language equivalence, and the Lean autoformalization line decides mutual
provability between statements. Where the target is a program specification,
evaluators execute the artifact and measure its strength with mutants, as
nl2postcond does. Where the target is a whole transition system, evaluators stop
at parsing, execution, and declared properties.

TLA+ sits in that last group. The three prior natural-language-to-TLA+
benchmarks are all from one group at Loyola University Chicago: FormalLM (205
tasks, ICSOFT 2026), TLA-Prover (30 held-out tasks, ICSOFT 2026), and TLA+-Bench
(403 gold tasks, preprint). Their criteria strengthen in order: SANY plus TLC,
then a mutation tier that refutes vacuous candidates, then full state-space
exploration with a tautology screen and a mutation test. FM-Bench (ACL 2025)
adds a fourth, weaker TLA+ evaluation inside a five-language corpus. None
compares the candidate's behavior with the reference in both directions;
TLA+-Bench says so explicitly.

The two-way equivalence criterion itself is **not new**. BEq (ICLR 2025) is the
origin, BEq+ (EMNLP 2025) made it symbolic and cheap, and CLEVER (NeurIPS 2025)
requires a machine-checked equality proof against a held-out reference. The 2026
literature applies the same shape to SystemVerilog assertions and to LTL. What
is unoccupied is the transfer to behavioral state-machine specifications, where
a model checker rather than a prover decides the two directions. The paper's
claim was narrowed to that.

## Same-Goal Works

| # | Title | Authors | Year | Venue | Key contribution | Relation to our goal | Link |
|---|---|---|---|---|---|---|---|
| 1 | Can LLMs Write Correct TLA+ Specifications? (FormalLM) | Bisharat et al. | 2026 | ICSOFT 2026, pp. 39–50 | 205 TLA+ tasks from `tlaplus/examples`; SANY + TLC; 30 models | Closest prior benchmark; no vacuity, equivalence, or contamination control | [arXiv](https://arxiv.org/abs/2606.05792) |
| 2 | TLA-Prover | Spencer et al. | 2026 | ICSOFT 2026, pp. 627–636 | 30 held-out tasks, four tiers; Diamond mutates the invariant and requires TLC to refute it | First TLA+ vacuity gate; held-out split controls fine-tuning leakage only | [arXiv](https://arxiv.org/abs/2606.06133) |
| 3 | TLA+-Bench | Bisharat et al. | 2026 | (preprint) | 403 gold + 897 silver from 13 repos; full state space, tautology screen, mutation test, canary string | Strongest prior criterion. Only 291/403 configs name a property. States it does not certify behavioral equivalence and makes no contamination-controlled claim. Descriptions are model-written | [arXiv](https://arxiv.org/abs/2607.23425) |
| 4 | From Informal to Formal (FM-Bench) | Cao et al. | 2025 | ACL 2025, pp. 26984–27003 | 5 languages incl. TLA+; TLA+ slice = 57 proofs + 118 segments from `tlaplus/Examples` | Only other peer-reviewed NL→TLA+ evaluation. Scores verifier exit status; publishes no TLC configuration; GPT-4o wrote the descriptions | [ACL](https://aclanthology.org/2025.acl-long.1310/) |
| 5 | CLEVER | Thakur et al. | 2025 | NeurIPS 2025 | 161 tasks from HumanEval; proves the generated Lean 4 spec equal to a held-out reference, then proves the implementation | Closest published equality-against-hidden-reference criterion | [arXiv](https://arxiv.org/abs/2505.13938) |
| 6 | Reliable Evaluation and Benchmarks for Statement Autoformalization | Poiroux, Weiss, Kunčak, Bosselut | 2025 | EMNLP 2025, pp. 17947–17969 | ProofNet# (371) + RLM25 (619); BEq+ proves each statement from the other | Best contamination control in the set: projects begun after Oct 2023 plus a measured leakage audit. BEq+ precision 98.0%, recall 48.3% | [arXiv](https://arxiv.org/abs/2406.07222) |
| 7 | Rethinking and Improving Autoformalization (BEq) | Liu, Zheng, Lu, Cao, Yan | 2025 | ICLR 2025 (Spotlight) | Bidirectional Extended Definitional Equivalence | **Origin of the two-way equivalence criterion.** Must be cited as prior art | [OpenReview](https://openreview.net/forum?id=hUb2At2DsQ) |
| 8 | Formal Specifications from Natural Language | Hahn et al. | 2022 | (preprint) | 6 data sets for regex, FOL, LTL | Decides regular-language equivalence — equivalence checking where the formalism is decidable | [arXiv](https://arxiv.org/abs/2206.01962) |
| 9 | nl2spec | Cosler et al. | 2023 | CAV 2023, pp. 383–396 | 36 expert-written LTL tasks; parser plus expert intent judgment | Human judgment, not a machine criterion | [arXiv](https://arxiv.org/abs/2303.04864) |
| 10 | nl2postcond | Endres et al. | 2024 | FSE 2024 | 164 EvalPlus tasks; executes assertions on hidden tests; mutant-killing measures strength | Closest program-level analogue: held-out executable reference plus a strength check | [arXiv](https://arxiv.org/abs/2310.01831) |
| 11 | LLM-Aided Automatic Modeling for Security Protocol Verification | Mao et al. | 2025 | ICSE 2025, pp. 642–654 | 18 protocols; output is Sapic+ compiled to Tamarin; 10/18 correct | Calls property agreement "equivalence" without comparing behavior | [DOI](https://doi.org/10.1109/ICSE55347.2025.00197) |
| 12 | P2FGPT | Li et al. | 2025 | Scientific Reports 15:11866 | 106 subprotocols from 4 ProVerif demos | **Generates only the declaration part.** ProVerif runs as a syntax checker after the authors append a fixed process and goals | [DOI](https://doi.org/10.1038/s41598-025-93373-y) |
| 13 | CrypFormBench | Li et al. | 2026 | FSE 2026, PACMSE 3(FSE), pp. 4025–4047 | 100 files × 7 verifier languages, 677 schemes; verdict match | Runs complete formal code; contamination discussed, not controlled | [DOI](https://doi.org/10.1145/3808184) |

## Same-Approach Works

Code-input specification work. The task shape is close, but the input is source
code, not prose, so these stay in prose and out of the table.

| # | Title | Year | Venue | Shared technique |
|---|---|---|---|---|
| 1 | SysMoBench | 2026 | (preprint; one source says ICLR 2026 — unconfirmed) | Code→TLA+; trace conformance against code-derived traces, one direction only |
| 2 | Specula | 2026 | (preprint) | Agentic code→TLA+ synthesis and model checking, 48 projects, 249 bugs |
| 3 | LiveFMBench | 2026 | (preprint) | 630 ACSL tasks; temporal split (pre-2025 vs SV-COMP 2025); anti-gaming faithfulness filter drops accuracy ~20 points |
| 4 | Verina | 2025/26 | (preprint; ICLR 2026 unconfirmed) | 189 NL→Lean 4 tasks; 10-gram decontamination against The Stack found zero matches |
| 5 | VeriEquivBench | 2026 | ICLR 2026 (paper header only) | NL→Dafny; bidirectional implication between the model's **own** spec and code — self-consistency, not a hidden reference |

## Key Prior Results

- **Two-way equivalence is prior art.** BEq (ICLR 2025) accepts iff both
  implication directions hold. BEq+ replaced the LLM prover with a symbolic
  tactic cascade. Do not claim the idea as new.
- **Automatic proof search is incomplete.** BEq+ reports 98.0% precision but
  48.3% recall, falling to 29.6% on statements over 165 characters. The authors
  recommend it for ranking models, not for judging single instances.
- **A model checker decides, a prover searches.** At a declared finite scope,
  two-way trace inclusion is decided exhaustively. This is the substantive
  difference between our criterion and the Lean line.
- **TLA+-Bench already runs a vacuity check.** Its mutation test plus
  substantive-pass screen cover the vacuity column. Our earlier draft marked
  this wrong.
- **TLA+-Bench disclaims contamination control** ("we make no
  contamination-controlled claim"). Its canary string detects a *future* corpus
  leak; it is not a control on this evaluation.
- **Reference descriptions are often model-written.** TLA+-Bench used GPT-5 and
  Claude Opus 4.5 with a human faithfulness audit; FM-Bench used GPT-4o with no
  human validation step.

## Gaps Identified

- No contamination-aware benchmark exists for TLA+, Alloy, LTL, SMT-LIB, or
  Event-B. The searches for each returned nothing.
- No benchmark accepts a generated state-machine model iff it mutually refines,
  or is bisimilar to, a hidden reference. `tlaplus/TLAiBench` names the goal in
  its README but ships no scorer.
- Cryptographic protocol work targets CPSA in four separate papers, none of
  which the paper cites. Not required for the current claim.

## Table inclusion rule

Table 1 lists **benchmarks only**: a published evaluation set plus an acceptance
criterion. Data-set and tool papers stay in the prose, because their task counts
are not comparable evaluation sets. Excluded on that rule:

- **Hahn et al. (2022)** — releases about 1.1M paired items across six data
  sets and fine-tuned models; the metric is exact sequence match, with a
  language-equivalence check for regular expressions alone.
- **P2FGPT (2025)** — the 106 subprotocols come from truncating four ProVerif
  demos, the output is only the declaration part of a model, and the score is
  BLEU and ROUGE against manual references.

The table also has two groups, not three. A protocol document is a
natural-language description, so the cryptographic work sits with the other
non-TLA+ targets.

## Corrections applied to the paper

1. TLA+-Bench: vacuity ✗→✓, contamination ✓→✗ (the paper disclaims it).
2. FormalLM and TLA-Prover: task provenance is `tlaplus/examples`, previously
   marked "not reported".
3. Mao et al.: the generated artifact is Sapic+ compiled to Tamarin, not a
   hand-written Tamarin model.
4. Added CLEVER, Poiroux et al., BEq, and FM-Bench; FM-Bench also added to the
   intro's list of natural-language-to-TLA+ benchmarks.
5. Narrowed the novelty claim from "we define this bidirectional acceptance
   test" to bringing it to TLA+ specifications.
6. Table restricted to benchmarks, and the cryptographic group merged into
   the other-formal-language group.
7. Figure 1(b) redrawn as a funnel over the five gates, using the same check
   names as the table: static, execution, vacuity, equivalence.
8. Venues fixed: nl2spec = CAV 2023 pp. 383–396; FM-Bench = ACL 2025;
   FormalLM and TLA-Prover = ICSOFT 2026 with page ranges; Hahn et al. and
   TLA+-Bench remain preprints.

## Unverified, do not cite without checking

- SysMoBench's venue (preprint vs ICLR 2026) — two sources disagree.
- VeriEquivBench's ICLR 2026 acceptance (paper header only; DBLP query failed).
- RLM25's public download location.
