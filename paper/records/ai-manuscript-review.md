# AI manuscript consistency review

Codex reviewed the final manuscript against the audited 472-run records. The
review covered every result-bearing section, table, figure, macro, and public
record. It did not inspect private behavior witnesses.

## Findings and disposition

| Finding | Disposition |
|---|---|
| The previous notes described 16 tasks, three attempts, and pass@3. | Removed. The paper now describes 118 tasks and pass@1. |
| The old result set selected only tasks with a successful source rewrite. | Removed. Bounded execution is now the only admission property. All 118 admitted tasks enter the plan. |
| Persistent evaluator errors could become candidate failures. | Fixed. The public matrix keeps 73 infrastructure exclusions outside the official denominator. |
| The eligible-run rate and the task-macro rate differed after exclusions. | Fixed. The paper reports 14.3% by eligible run and 12.8% by task macro. |
| Passing all five checks was described as the official result. | Fixed. Sixty-six runs pass all checks. Nine exceed the accounting budget. The official result contains 57 passes. |
| The submission archive assumed that all saved files were UTF-8 and within evaluator intake limits. | Fixed. The archive stores exact declared files, supports base64, keeps the full scorer digest, and omits undeclared scratch files from invalid submissions. |
| The final audit required a score-stage task digest even when all submissions stopped before scoring. | Fixed. The audit accepts a current positive-control digest only when all available score digests agree. |
| Negative controls were required to detect every generated defect before the audit could complete. | Fixed. Detection remains measured. The audit now reports 102 detections, 38 misses, and 60 execution errors without changing model outcomes. |
| The Limitations section had too many separate items. | Fixed. Eleven items were removed or consolidated. Four short items remain, with 298 text words. |

## Final consistency checks

- The plan contains 472 unique agent, model, task, and seed identities.
- The generation checkpoint contains 472 eligible final generations.
- The score record contains 399 eligible outcomes and 73 infrastructure
  exclusions.
- The official result contains 57 passes.
- The task-macro pass rate is 12.8%.
- The eligible-run pass rate is 14.3%.
- The paper uses pass@1 only.
- The paper does not rank the four configurations.
- The paper reports the control failures and exclusions directly.
- The paper contains four limitation items.

This is an AI consistency review. It is not an independent expert validation
of the evaluator or the formal specifications.
