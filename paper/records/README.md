# Evaluation record inventory

This directory stores the public evidence for the paper. The tracked files
support independent analysis without access to a local result workspace.

## Clean AI-only evaluation

The following files form the final clean evidence set:

| File | Evidence |
| --- | --- |
| `clean-evaluation-plan.json` | Models, seeds, limits, task set, and required artifacts |
| `clean-generation-checkpoint.json` | Sanitized generation result for each run |
| `clean-generation-retries.json` | Sanitized record and digests for each replaced attempt |
| `clean-agent-submissions.json` | Exact UTF-8 files from each final agent submission |
| `clean-evaluation-runs.json` | Public score and check result for each run |
| `clean-agent-process.json` | Count-only process evidence for each run |
| `clean-agent-behavior-insights.json` | Derived attrition, failure direction, consistency, resource, and process contrasts |
| `clean-evaluation-summary.json` | Combined metrics and uncertainty intervals |
| `clean-evaluation-summary.txt` | Text form of the combined metrics |
| `clean-task-mix-findings.json` | Task and model failure profiles |
| `reference-calibration.json` | Positive reference controls |
| `behavior-control-calibration.json` | Omitted-behavior and extra-behavior controls |
| `clean-evaluation-audit.json` | Cross-file counts, digests, and audit result |
| `ai-manuscript-review.md` | Read-only AI review and the disposition of each finding |

Run `scripts/snapshot-clean-evaluation` during generation. This command
replaces the generation checkpoint, the submission archive, and the process
record with a deterministic snapshot. Run
`scripts/finalize-clean-evaluation` after serial scoring. This command creates
the complete evidence set and the audit.

The audit matches all 192 run identities. It also matches the submission
digests and recomputes the derived results. Use the final audited files for
paper claims. Use an earlier Git commit only to inspect experiment progress.

The combined summary counts raw check failure markers. A package-build
failure has downstream behavior failure markers even though no comparison
runs. Use `clean-agent-behavior-insights.json` for semantic disagreement
counts. It requires a successful package build before it classifies behavior.

Run `make -C paper figures` after the clean task-mix findings change. This
command excludes the official TLA+ examples and regenerates the effectiveness
and efficiency figure from the audited records.

The final process artifact has 191 complete event traces. One Terra run for
`kame-orphan-chain-adoption`, seed 1, has two malformed event records. The
artifact marks this trace as incomplete. Its event counts are lower bounds.
The process-feature contrasts exclude this one row. The exact submission,
official score, check results, resource counts, and all non-process analyses
retain the run.

## Excluded private data

Do not commit raw prompts, event text, standard error, tool output, local
paths, workspaces, or private evaluator records. These files can expose the
private evaluation boundary or local machine data. The public evidence keeps
exact submissions, safe counts, failure categories, and digests where they
support analysis.

## Historical pilot records

Files without the `clean-` prefix record the earlier exposed-source pilot or
its design checks. Keep these files separate from the clean AI-only evidence.
The paper does not combine the two result sets as paired observations.
