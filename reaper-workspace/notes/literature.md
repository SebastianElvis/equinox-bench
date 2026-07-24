# Literature Review

## Landscape Summary

Agent benchmark figures usually explain one of three systems. Dataset figures
show how a real source becomes an executable task. Interaction figures show the
agent, the environment, and the action-feedback loop. Evaluation figures show
the task configuration, hidden state, executable checks, and final score.
Strong figures combine these systems but keep their trust boundaries visible.

The PDF and text-extraction cache is in `.context/literature-papers/`. The
cache is local and is not part of the repository.

SWE-bench and CORE-Bench start with real repositories and connect each source
artifact to a task and an executable evaluator. AppWorld goes further. Its task
generator figure separates the task input, the initial environment state, the
hidden evaluation data, and the validation solution. WebArena, OSWorld,
AndroidWorld, and tau-bench show the runtime loop. They also show that the
evaluator reads the resulting state instead of comparing one expected action
sequence. ToolSandbox distinguishes authored scenario data from data that an
agent produces during the run.

These patterns support a two-pipeline figure for TLA-AgentBench. The first
pipeline must show the external repository, the byte-preserving import, the
four parts of a task package, the evidence audit, and the generated metadata
index. The second pipeline must show the experiment plan, task-and-seed
expansion, the public generation view, the isolated agent and brokered tools,
the private post-generation evaluator, one run record, and score aggregation.

## Same-Goal Works

These papers evaluate an agent against executable tasks or environments.

| # | Title | Authors | Year | Venue | Key contribution | Relation to our goal | Link | Local path |
|---|---|---|---|---|---|---|---|---|
| 1 | AgentBench | Liu et al. | 2023 | ICLR 2024 | Unifies eight interactive environments. | Shows a central agent connected to distinct task environments. | [arXiv](https://arxiv.org/abs/2308.03688) | `.context/literature-papers/2308.03688v3*.pdf` |
| 2 | SWE-bench | Jimenez et al. | 2023 | ICLR 2024 | Builds executable repository tasks from issues and pull requests. | Shows both the raw-source funnel and the source-to-submission-to-test path. | [arXiv](https://arxiv.org/abs/2310.06770) | `.context/literature-papers/2310.06770v3*.pdf` |
| 3 | WebArena | Zhou et al. | 2023 | ICLR 2024 | Provides self-hosted websites and functional evaluators. | Shows an action-feedback loop and a separate functional success check. | [arXiv](https://arxiv.org/abs/2307.13854) | `.context/literature-papers/2307.13854v4*.pdf` |
| 4 | VisualWebArena | Koh et al. | 2024 | LLMAgents at ICLR 2024 | Adds visually grounded tasks to self-hosted web environments. | Shows task examples around one shared environment without exposing evaluator internals. | [arXiv](https://arxiv.org/abs/2401.13649) | `.context/literature-papers/2401.13649v2*.pdf` |
| 5 | OSWorld | Xie et al. | 2024 | NeurIPS 2024 Datasets and Benchmarks | Runs agents in configured virtual machines with executable evaluation. | Makes setup, agent interaction, post-processing, evaluation, and reward concrete. | [arXiv](https://arxiv.org/abs/2404.07972) | `.context/literature-papers/2404.07972v2*.pdf` |
| 6 | tau-bench | Yao et al. | 2024 | ICLR 2025 | Evaluates tool agents with users, policies, APIs, and state-based rewards. | Clearly marks data that the agent can see and hidden task annotations. | [arXiv](https://arxiv.org/abs/2406.12045) | `.context/literature-papers/2406.12045v1*.pdf` |
| 7 | AppWorld | Trivedi et al. | 2024 | ACL 2024 | Generates stateful app tasks with validation solutions and robust state checks. | Its task-generator figure is the closest model for our task-package construction. | [ACL Anthology](https://aclanthology.org/2024.acl-long.850/) | `.context/literature-papers/2407.18901v1*.pdf` |
| 8 | AndroidWorld | Rawles et al. | 2024 | ICLR 2025 | Dynamically instantiates mobile tasks with setup, success, and teardown logic. | Shows task code, a stateful environment, an agent loop, and a reward in one view. | [arXiv](https://arxiv.org/abs/2405.14573) | `.context/literature-papers/2405.14573v5*.pdf` |
| 9 | ToolSandbox | Lu et al. | 2024 | (preprint) | Evaluates stateful tool use with milestones and minefields over arbitrary trajectories. | Separates authored scenario definitions from on-policy run evidence. | [arXiv](https://arxiv.org/abs/2408.04682) | `.context/literature-papers/2408.04682v2*.pdf` |
| 10 | CORE-Bench | Siegel et al. | 2024 | TMLR 2025 | Evaluates agents that reproduce results from research repositories. | Shows repository and prompt inputs, an isolated machine, a report, and post-run criteria. | [OpenReview](https://openreview.net/forum?id=BsMMc4MEGS) | `.context/literature-papers/2409.11363v2*.pdf` |

## Same-Approach Works

These papers use similar task grouping or diagnostic presentation.

| # | Title | Authors | Year | Venue | Key contribution | Shared technique | Link | Local path |
|---|---|---|---|---|---|---|---|---|
| 1 | AgentBoard | Ma et al. | 2024 | NeurIPS 2024 Datasets and Benchmarks | Adds progress and skill diagnostics to nine agent tasks. | Connects per-task interaction evidence to several aggregate views. | [arXiv](https://arxiv.org/abs/2401.13178) | `.context/literature-papers/2401.13178v2*.pdf` |
| 2 | GAIA | Mialon et al. | 2023 | ICLR 2024 | Defines three levels of general-assistant tasks with exact-answer evaluation. | Uses a small capability hierarchy and avoids an overloaded system diagram. | [arXiv](https://arxiv.org/abs/2311.12983) | `.context/literature-papers/2311.12983v1*.pdf` |

## Citation Graph

The backward graphs for SWE-bench, WebArena, and OSWorld connect agent
evaluation to execution-feedback coding tasks, embodied environments, web
navigation, and functional programmatic checks. The forward graphs show three
active directions: more realistic computer environments, stronger
repository-level tasks, and more diagnostic or robust scoring. The graph API
returned a useful backward graph for SWE-bench and WebArena. It returned no
backward references for OSWorld. Forward results were dominated by very recent
work, so this review uses them only to confirm the direction of the field.

## Key Prior Results

- A benchmark figure must show what comes from the source and what the
  benchmark author creates. SWE-bench Figure 2 uses named filters. AppWorld
  Figure 3 uses separate setup, task input, environment state, and evaluation
  data.
- The agent loop is not the evaluator. WebArena Figure 1 and OSWorld Figure 2
  draw the action-feedback loop first. They draw functional or execution-based
  evaluation as a separate path.
- A state-based evaluator permits multiple valid trajectories. WebArena,
  AppWorld, tau-bench, AndroidWorld, and ToolSandbox all make this distinction
  important.
- Hidden data needs a visible boundary. Tau-bench states that the agent sees
  tools and policies but not task annotations. ToolSandbox uses different
  colors for human-authored scenario data and run-time rollout data.
- Repeated runs and aggregation are separate units. Tau-bench introduces a
  repeated-trial reliability metric. AgentBoard connects detailed trajectories
  to aggregate diagnostics.

## Gaps Identified

Most benchmark overview figures omit provenance and content hashes. Many also
hide the transition from raw source material to the final task package. They
often show a reward but do not show the result record that supports later
reproduction.

TLA-AgentBench needs all three details because provenance, evaluator isolation,
and repeatability are part of the benchmark contract. The refactored figure
must therefore show:

- the exact external source inputs and the byte-preserving import;
- the public, analysis, and private parts of one task package;
- the property index as a generated artifact, not a manually selected set;
- one task-and-seed slot rather than one candidate for the whole dataset;
- the public agent view and the private evaluator view;
- the post-generation trust-boundary transition;
- the per-run record before aggregate metrics.

## Paper Index

| Paper | Link | Local PDF | Notes |
|---|---|---|---|
| SWE-bench | [arXiv](https://arxiv.org/abs/2310.06770) | `.context/literature-papers/2310.06770v3*.pdf` | `papers/2310.06770-notes.md` |
| WebArena | [arXiv](https://arxiv.org/abs/2307.13854) | `.context/literature-papers/2307.13854v4*.pdf` | `papers/2307.13854-notes.md` |
| OSWorld | [arXiv](https://arxiv.org/abs/2404.07972) | `.context/literature-papers/2404.07972v2*.pdf` | `papers/2404.07972-notes.md` |
| tau-bench | [arXiv](https://arxiv.org/abs/2406.12045) | `.context/literature-papers/2406.12045v1*.pdf` | `papers/2406.12045-notes.md` |
| AppWorld | [ACL](https://aclanthology.org/2024.acl-long.850/) | `.context/literature-papers/2407.18901v1*.pdf` | `papers/2407.18901-notes.md` |
| AndroidWorld | [arXiv](https://arxiv.org/abs/2405.14573) | `.context/literature-papers/2405.14573v5*.pdf` | `papers/2405.14573-notes.md` |
| CORE-Bench | [OpenReview](https://openreview.net/forum?id=BsMMc4MEGS) | `.context/literature-papers/2409.11363v2*.pdf` | `papers/2409.11363-notes.md` |
