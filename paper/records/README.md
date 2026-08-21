# Evaluation record inventory

This directory stores the public pass@3 evidence for the paper. The tracked
files support independent analysis without access to a local result workspace.

`pass3-codex/` stores the earlier checkpoint for the two Codex configurations.
The files in this directory store the final four-configuration campaign. The
paper reads only the final records and macros.

The archived run rows retain the historical `official_pass` and
`budget_compliant` fields. Those derived fields applied a token rule that the
experiment did not use. The paper analysis ignores those fields when a public
check record is present. It defines success as a pass on all five public checks.
It uses all 115 planned task groups for each configuration. Evaluator errors do
not reduce this denominator.

Run these commands to regenerate the final macros, tables, and figures:

```sh
make -C paper tables
make -C paper figures
make -C paper pdf
```

Do not commit raw prompts, event text, standard error, tool output, local paths,
workspaces, or private evaluator records. These files can expose hidden
evaluation data. The public evidence keeps safe verdicts, counts, declared
submission files, and digests. The private raw repository keeps submitted
bytes.
