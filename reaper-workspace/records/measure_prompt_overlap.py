"""Measure lexical overlap between a scored prompt and its pinned imports.

`docs/DATASET.md` describes this comparison as a manual release-check step.
This script performs it. It reports the share of prompt n-grams that also
occur in the imported source, and every distinctive source identifier that
the prompt repeats, classified against the declared observable interface.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

SCORED = (
    "chang-roberts-election",
    "priority-message-resource-pool",
    "readers-writers-fifo",
    "ring-credit-termination",
    "sequence-ring-multicast",
    "transaction-commit",
)
TLA_KEYWORDS = frozenset(
    {"BOOLEAN", "SUBSET", "UNION", "CHOOSE", "EXCEPT", "DOMAIN", "ENABLED",
     "UNCHANGED", "INSTANCE", "VARIABLES", "CONSTANTS"}
)
IDENTIFIER = re.compile(r"\b[A-Z][A-Za-z0-9]*[A-Z][A-Za-z0-9]*\b|\b[a-z]+_[a-z_]+\b")


def tokens(text: str) -> list[str]:
    return [word for word in re.split(r"[^A-Za-z0-9_]+", text.lower()) if word]


def ngrams(sequence: list[str], size: int) -> set[tuple[str, ...]]:
    return {tuple(sequence[i : i + size]) for i in range(len(sequence) - size + 1)}


def declared_names(package: Path, spec: dict) -> set[str]:
    names: set[str] = set()
    interface = package / "interface.yaml"
    sources = []
    if interface.is_file():
        sources.append(yaml.safe_load(interface.read_text(encoding="utf-8"))["interface"])
    if spec.get("observable"):
        sources.append(spec["observable"])
    for source in sources:
        for kind in ("constants", "variables", "actions", "operators"):
            for value in source.get(kind) or []:
                name = value["name"] if isinstance(value, dict) else str(value)
                names.add(re.split(r"[(\s]", name)[0])
    return names


def main() -> None:
    root = Path(__file__).resolve().parent.parent / "dataset" / "tasks"
    for task_id in SCORED:
        package = root / task_id
        spec = yaml.safe_load((package / "task.yaml").read_text(encoding="utf-8"))
        prompt = (package / "prompt.md").read_text(encoding="utf-8")
        modules, documents = [], []
        for item in spec["local_files"]:
            path = package / item["local_path"]
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            if item["source_path"].endswith(".tla"):
                modules.append(text)
            elif item["role"] == "document":
                documents.append(text)
        prompt_tokens = tokens(prompt)
        shares = {}
        for label, dataset, size in (
            ("tla8", modules, 8), ("doc8", documents, 8), ("tla5", modules, 5)
        ):
            dataset_grams = ngrams(tokens("\n".join(dataset)), size)
            prompt_grams = ngrams(prompt_tokens, size)
            shares[label] = 100.0 * len(prompt_grams & dataset_grams) / max(1, len(prompt_grams))
        declared = declared_names(package, spec)
        identifiers = {i for i in IDENTIFIER.findall("\n".join(modules)) if len(i) > 4}
        repeated = {i for i in identifiers if re.search(rf"\b{re.escape(i)}\b", prompt)}
        unexplained = sorted(repeated - declared - TLA_KEYWORDS)
        print(
            f"{task_id:32s} tla8={shares['tla8']:5.2f}% doc8={shares['doc8']:5.2f}% "
            f"tla5={shares['tla5']:5.2f}% repeated={len(repeated):2d} "
            f"declared={len(repeated & declared):2d} unexplained={unexplained}"
        )


if __name__ == "__main__":
    main()
