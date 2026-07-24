# Inspect integration

Install the optional dependency and build the evaluator image:

```sh
uv sync --extra inspect
docker build -f docker/Dockerfile -t tla-agent-bench:local .
```

`build_inspect_task` accepts any Inspect-compatible solver or agent. This keeps
the benchmark independent of a specific external-agent package:

```python
from pathlib import Path
from inspect_ai import eval
from inspect_ai.solver import basic_agent
from inspect_ai.tool import bash, python
from tla_agent_bench.inspect_adapter import build_inspect_task

solver = basic_agent(tools=[bash(), python()])
task = build_inspect_task(Path("dataset/tasks/token-ring-mutex"), solver=solver)
eval(task, model="provider/model")
```

A Codex CLI or Claude Code Inspect bridge can be passed in place of
`basic_agent`. Authentication and the external-agent installation belong in a
separate generation image; they are intentionally absent from the evaluator
image.

The generation container receives only the public task package and has no
network. After generation, the scorer copies only the declared submission files
out of that sandbox and launches a separate, networkless evaluator container
with the private task. Private checks are never mounted into the agent
container.

Private Inspect samples use a stable opaque `scored-<digest>` label. They omit
the descriptive task ID, source record, difficulty, repository path, and prompt
title from the sample, files, metadata, and redacted scorer result. The
delivered `interface.yaml` contains only the same solver-visible fields as the
supervised CLI runner. This prevents the Inspect path from becoming a
side-channel that identifies an anonymized private protocol.

Inspect enforces the 90-minute and 20,000,000-token limits. The adapter records
the 300-tool-call budget and uses a 300-message hard limit; experiment launchers
using bridge agents must additionally enforce the exact tool-event count,
because message count is not identical to tool calls.
