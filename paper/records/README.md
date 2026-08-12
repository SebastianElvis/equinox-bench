# Evaluation record inventory

This directory stores the public evidence for the paper. The tracked files
support independent analysis without access to a local result workspace.

## Clean AI-only evaluation

The following files form the final clean evidence set:

| File | Evidence |
| --- | --- |
| `clean-evaluation-plan.json` | Models, seeds, limits, task set, and required artifacts |
| `eval-task-set.json` | Exact task identifiers in the scored set |
| `clean-generation-checkpoint.json` | Sanitized generation result for each run |
| `clean-generation-retries.json` | Sanitized record and digests for each replaced attempt |
| `clean-agent-submissions.json` | Public-safe declared files and digests from each final agent submission |
| `clean-evaluation-runs.json` | Public score and check result for each run |
| `clean-agent-process.json` | Count-only process evidence for each run |
| `clean-agent-behavior-insights.json` | Derived attrition, failure direction, consistency, resource, and process contrasts |
| `clean-evaluation-summary.json` | Combined metrics and uncertainty intervals |
| `clean-evaluation-summary.txt` | Text form of the combined metrics |
| `clean-task-mix-findings.json` | Task and model failure profiles |
| `reference-calibration.json` | Positive reference controls |
| `behavior-control-calibration.json` | Omitted-behavior and extra-behavior controls |
| `clean-evaluation-audit.json` | Cross-file counts, digests, and audit result |
| `results-macros.tex` | LaTe numbers generated from the audited records |
| `paper-numbers.md` | Human-readable ledger of the final audited values |
| `clean-candidate-structure.json` | Surface counts of the archived candidate modules |
| `rq-metrics.md` | Human-readable tables for the research questions |
| `ai-manuscript-review.md` | Read-only AI review and the disposition of each finding |

Run `uv run tlabench snapshot-generation <result-roots>` during generation.
This command replaces the generation checkpoint, the submission archive,
and the process record with one deterministic snapshot. Run
`uv run tlabench finalize-campaign <result-roots>` after serial scoring.
This command calibrates the controls, rebuilds the complete evidence set,
writes the audit, regenerates the candidate-structure record and the macros,
and completes the plan.

The audit matches every planned run identity. It also matches the submission
digests and recomputes the derived records. The run file keeps a planned row
when the evaluator reports an error. The paper generator applies a separate
binary analysis to all planned rows. Only an official pass is a success. Every
other planned attempt is a failure. Use the final audited files for paper
claims. Use an earlier Git commit only to inspect experiment progress.

The combined summary counts raw check failure markers. A package-build
failure has downstream behavior failure markers even though no comparison
runs. Use `clean-agent-behavior-insights.json` for semantic disagreement
counts. It requires a successful package build before it classifies behavior.

Run `make -C paper figures` after the clean evaluation run record changes.
This command regenerates the effectiveness and efficiency figure and the
check-survival figure from the audited records.
Before a new campaign finishes, `tlaanalysis macros --preview` can write a
draft macro file for inspection. The final PDF build rejects this file. Run
the final campaign audit to generate strict result macros before you build the
PDF.

## Excluded private data

Do not commit raw prompts, event text, standard error, tool output, local
paths, workspaces, or private evaluator records. These files can expose the
private evaluation boundary or local machine data. The public evidence keeps
public-safe declared submission files, safe counts, failure categories, and
digests where they support analysis. The private raw repository keeps all
submitted bytes.

## Historical pilot records

Files without the `clean-` prefix record the earlier exposed-source pilot or
its design checks. Keep these files separate from the clean AI-only evidence.
The paper does not combine the two result sets as paired observations.
