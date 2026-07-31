# AI-only manuscript review

This record preserves the final independent paper review. Claude Code 2.1.220
ran the review with the `opus` model alias and high effort. The reviewer had
read-only access. It read the current paper and the six audited clean result
artifacts. It did not read private evaluator records or raw event text.

The reviewer returned the verdict `ready after minor fixes`. It independently
recomputed the main denominators, rates, task splits, control counts, resource
counts, and process coverage. It found no arithmetic error in the audited JSON
artifacts.

## Review findings and disposition

| Priority | Finding | Disposition |
| --- | --- | --- |
| P0 | The appendix named the execution failure but omitted one separate package-build failure. | Fixed. The text now names 14 invalid submissions, one package-build failure, and one later execution failure. |
| P1 | The paper used 78 cumulative semantic rejections and 80 behavior disagreements without reconciling them. | Superseded by the post-review cross-check. One of the two downstream failure records is a package-build placeholder with zero comparisons. The paper now reports 79 completed disagreements, of which 57 fail both directions. |
| P1 | The repair statement made an unsupported counterfactual claim. | Fixed. The statement now describes what each observed failure needs. |
| P1 | The control discussion generalized beyond two seeded defect families. | Fixed. The text limits the claim and states that 9 of 16 added-shape controls also lose source behavior. |
| P1 | The abstract did not state that source and interface size vary together. | Fixed. The abstract now states that the comparison does not identify a cause. |
| P1 | The 207-package inventory did not distinguish the 201-package release set. | Fixed in the abstract, introduction, and conclusion. |
| P2 | The timeout contrast could lose its 191-trace denominator when quoted. | Fixed. The denominator now appears in the same sentence. |
| P2 | The introduction gave a token-efficiency range without an uncertainty range. | Fixed. The introduction now reports only the pass-rate span. |
| P2 | The exploratory process finding had the same visual status as the four research-question findings. | Fixed. The label now says `Exploratory finding`. |
| P2 | The conclusion made a causal claim from process evidence selected after the evaluation. | Fixed. The conclusion now states that the result does not show a cause. |
| P3 | Four appendix sentences contained stale substitution errors. | Fixed. The source module, specification, leak, and resolver statements now use the intended terms. |
| P3 | One figure source comment used the wrong figure number. | Fixed. |
| P3 | The main file contained a stale placeholder comment. | Fixed. |

## Reviewer confirmations

- All four research questions have an explicit finding and implication.
- The three future experiments are concrete and traceable to observed results.
- The eligibility and denominator rules are consistent.
- The observed pass@3 limitations are correct.
- The task table matches all 16 clean task records.
- The trust-boundary description matches the architecture.

The experiment uses no human baseline and no human counterexample review.

## Post-review cross-check

The reviewer checked combined verdict fields but did not distinguish a
downstream failure marker from a completed behavior comparison. The evaluator
does not run behavior comparison after package build fails. That record has
`checks_run: 0` for both behavior checks. A later cross-check against the
scoring implementation corrected the semantic counts from 80 to 79
disagreements and from 58 to 57 bidirectional disagreements. One separate run
fails execution and receives two completed disagreement verdicts. The official
98-of-192 acceptance result and every cumulative survival count are unchanged.
