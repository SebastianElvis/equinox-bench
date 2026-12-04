# EQUINOX

EQUINOX is a benchmark for coding agents that write TLA+. Each task gives the
agent a natural-language description of a concurrent or distributed protocol.
The agent must write a TLA+ specification with the same behavior as the
protocol. The agent works offline.

The benchmark holds 201 tasks from 51 open-source projects. Each task comes
from a TLA+ or PlusCal specification that another project wrote. That
specification is the hidden scoring reference. The paper evaluates agents on
115 of these tasks.

## How it works

The curator imports each source specification without change. The curator
then writes a prompt from the source project's own documentation.

![Dataset construction](docs/assets/dataset-pipeline.svg)

The agent reads only the task input. The evaluator then compares the
agent's module with the hidden source module. It does not use source
similarity or a language-model judge. Five checks, G1 to G5, must pass. G4 and
G5 together require bounded trace equivalence.

![Evaluation](docs/assets/evaluation-flow.svg)

## Get started

```sh
uv sync --extra dev
./scripts/fetch-tools
./scripts/build-sany-shim
uv run pytest
```

Read [`docs/USAGE.md`](docs/USAGE.md) to score a submission or run an agent.

## Documentation

| Document | Topic |
|----------|-------|
| [`docs/USAGE.md`](docs/USAGE.md) | Install, score a submission, run an agent, and use the commands. |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | The two workflows, the boundaries, and the code layout. |
| [`docs/DATASET.md`](docs/DATASET.md) | The source rules and the task curation process. |
| [`docs/EVALUATION.md`](docs/EVALUATION.md) | The five checks, the sandbox, and the evaluator image. |
| [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md) | The open limitations. |
| [`REPRODUCE.md`](REPRODUCE.md) | Rebuild every paper number from the released records. |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Rules for a pull request. |

## Paper

The [first EQUINOX paper](https://neurips.cc/virtual/2026/172937) appeared at
the NeurIPS 2026 workshop
[Who Verifies the Agents? Toward Reliable Agent Development](https://neurips.cc/virtual/2026/workshop/137488).
The `paper/` directory holds
the current paper source. Read [Citation](#citation) to cite it.

## License

The evaluation system and the newly written code use the Apache-2.0
[`LICENSE`](LICENSE). Imported files under `dataset/tasks/<task>/upstream/`
keep their original licenses. Each task manifest records the license of its
source.

## Citation

Cite EQUINOX with this BibTeX entry:

```bibtex
@inproceedings{han2026equinox,
  title     = {{EQUINOX}: Benchmarking Natural-Language-to-{TLA+}
               Formalisation by Bounded Trace Equivalence},
  author    = {Han, Runchao},
  booktitle = {NeurIPS 2026 Workshop on Who Verifies the Agents?
               Toward Reliable Agent Development},
  year      = {2026},
  url       = {https://neurips.cc/virtual/2026/172937}
}
```
