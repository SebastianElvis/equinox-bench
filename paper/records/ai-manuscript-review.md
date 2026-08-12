# AI manuscript consistency review

Codex reviewed the final manuscript against the audited 472-run records. The
review covered every result-bearing section, table, figure, macro, and public
record. It did not inspect private behavior witnesses.

## Findings and disposition

| Finding | Disposition |
|---|---|
| The previous notes described 16 tasks, three attempts, and pass@3. | Removed. The paper now describes 118 tasks and pass@1. |
| The old result set selected only tasks with a successful source rewrite. | Removed. Bounded execution admits 119 tasks. The score plan contains the 118 bounded tasks that also have a complete private source-state alias map. |
| The paper excluded evaluator errors and used a different denominator for each model. | Fixed. Every model rate now uses all 118 planned attempts. The binary analysis counts an evaluator error as a failed attempt. |
| The paper used two combined pass rates. | Fixed. The paper now reports one combined rate: 57/472, or 12.1%. |
| Passing all five checks was described as the official result. | Fixed. Sixty-six runs pass all checks. Nine exceed the accounting limit. The official result contains 57 passes. |
| Figure 3 ended before the accounting limit, so its 23.9% result for `gpt-5.6-sol` did not match the 15.2% official rate in Figure 2. | Fixed. Figure 3 now adds the official stage. All four endpoints match Figure 2 and Table 2. |
| The RQ1 answer did not use the full planned matrix. | Fixed. The answer now uses all 472 planned attempts. |
| The design section said that one check must pass before the evaluator runs the next check. | Fixed. The evaluator records all check markers for a scored submission. The figure shows a cumulative acceptance conjunction. |
| The submission archive assumed that all saved files were UTF-8 and within evaluator intake limits. | Fixed. The public archive stores safe declared files, supports base64, and keeps digests for the full submission and each omitted declared file. The private raw repository keeps all bytes. |
| The final audit required a score-stage task digest even when all submissions stopped before scoring. | Fixed. The audit accepts a current positive-control digest only when all available score digests agree. |
| Negative controls were required to detect every generated defect before the audit could complete. | Fixed. Detection remains measured. The audit now reports 102 detections, 38 misses, and 60 execution errors without changing model outcomes. |
| The Limitations section had too many separate items. | Fixed. Eleven items were removed or consolidated. Four short items remain, with 298 text words. |

## Final consistency checks

- The plan contains 472 unique agent, model, task, and seed identities.
- The generation checkpoint contains 472 final generations.
- The score record contains 472 planned attempts and 73 evaluator errors.
- The binary analysis counts all 73 evaluator errors as failed attempts.
- The official result contains 57 passes.
- Sixty-six runs pass all five checks. The accounting limit excludes 9 of them.
- The planned-attempt pass rate is 57/472, or 12.1%.
- Every per-model denominator is 118.
- Figure 3 ends at the official rates of 19.5%, 8.5%, 11.9%, and 8.5%.
- The paper uses pass@1 only.
- The paper does not rank the four configurations.
- The paper reports the control failures and exclusions directly.
- The paper contains four limitation items.

This is an AI consistency review. It is not an independent expert validation
of the evaluator or the formal specifications.
