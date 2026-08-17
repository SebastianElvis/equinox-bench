# Evaluation record inventory

This directory stores the public pass@3 evidence for the paper. The tracked
files support independent analysis without access to a local result workspace.

`pass3-codex/` stores the public records for the two Codex configurations. It
fixes 115 tasks and stores 690 privacy-safe attempts. Its summary and LaTeX
macros are generated from those rows. The paper keeps inline placeholders for
the Claude values.

Run this command to regenerate the Codex summary and macros:

```sh
uv run tlaanalysis pass3-checkpoint \
  --runs paper/records/pass3-codex/evaluation-runs.json \
  --task-set paper/records/pass3-codex/eval-task-set.json \
  --output-summary paper/records/pass3-codex/summary.json \
  --output-macros paper/records/pass3-codex/results-macros.tex
```

Do not commit raw prompts, event text, standard error, tool output, local paths,
workspaces, or private evaluator records. These files can expose hidden
evaluation data. The public evidence keeps safe verdicts, counts, declared
submission files, and digests. The private raw repository keeps submitted
bytes.
