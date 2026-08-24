"""Propose the source initial and next-state operators for a task package.

A behavior contract names the operator that starts the source specification and
the operator that steps it. A curator reads both from the declared finite
configuration. This tool reads the same two names and proposes them, so that a
curator reviews one derivation instead of transcribing it.

The tool proposes. The reference candidate check accepts or rejects the proposal.
A wrong name makes the source-derived positive control fail the behavior
comparison, so no proposal enters a contract without that check.

The tool refuses to guess. It reports the reason when a specification does not
reduce to one initial operator and one next-state operator.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import yaml

from tla_toolkit.signatures import strip_comments
from tla_agent_bench.task_package import TASK_MANIFEST


DEFINITION = re.compile(
    r"^(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*(?:\((?P<parameters>[^)]*)\))?\s*==",
    re.MULTILINE,
)
BOX_ACTION = re.compile(r"\[\]\s*\[(?P<body>.+?)\]_", re.DOTALL)
IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _definitions(text: str) -> dict[str, str]:
    """Return each top-level definition body, keyed by its name."""

    text = strip_comments(text)
    bodies: dict[str, str] = {}
    matches = list(DEFINITION.finditer(text))
    for index, match in enumerate(matches):
        if match.group("parameters"):
            continue
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[start:end]
        body = re.split(r"^={4,}", body, maxsplit=1, flags=re.MULTILINE)[0]
        body = re.split(r"^-{4,}", body, maxsplit=1, flags=re.MULTILINE)[0]
        bodies[match.group("name")] = body.strip()
    return bodies


def _conjuncts(body: str) -> list[str]:
    """Split one definition body into its top-level conjuncts."""

    parts = [part.strip() for part in re.split(r"(?<!/)\s/\\\s|^\s*/\\\s", body, flags=re.MULTILINE)]
    return [part for part in parts if part]


def resolve(text: str, entry: str, *, depth: int = 0) -> dict[str, object]:
    """Reduce one specification name to an initial and a next-state operator."""

    if depth > 8:
        return {"error": f"{entry} does not reduce within eight steps"}
    bodies = _definitions(text)
    if entry not in bodies:
        return {"error": f"module does not define {entry}"}
    body = bodies[entry]

    box = BOX_ACTION.search(body)
    if box is None:
        # A specification that names another specification, such as
        # `FairSpec == /\ Spec`, carries no action of its own.
        names = [
            part
            for part in _conjuncts(body)
            if IDENTIFIER.match(part) and part in bodies and part != entry
        ]
        if len(names) == 1:
            inner = resolve(text, names[0], depth=depth + 1)
            if "error" not in inner:
                inner["via"] = [entry, *inner.get("via", [])]
            return inner
        return {"error": f"{entry} names no [][...]_vars action"}

    action = box.group("body").strip()
    if not IDENTIFIER.match(action):
        return {
            "error": f"{entry} steps a compound action, not one operator: {action}"
        }

    initial = [
        part
        for part in _conjuncts(body[: box.start()])
        if IDENTIFIER.match(part) and part in bodies and part != entry
    ]
    if len(initial) != 1:
        return {
            "error": (
                f"{entry} does not name exactly one initial operator: "
                + (", ".join(initial) or "none")
            )
        }
    return {"init": initial[0], "next": action, "via": [entry]}


def propose(task_root: Path) -> dict[str, object]:
    task = yaml.safe_load((task_root / TASK_MANIFEST).read_text(encoding="utf-8"))
    record = task["source_record"]
    root_module = task_root / "upstream" / record["root"]
    # A root module can inherit its specification from a module that it extends
    # or instantiates, so read the whole imported module set. The root comes
    # first, and a later definition never replaces an earlier one.
    modules = [root_module] + [
        task_root / item["local_path"]
        for item in task["local_files"]
        if item["role"] == "dependency"
        and item["local_path"].endswith(".tla")
        and task_root / item["local_path"] != root_module
    ]
    text = "\n".join(
        item.read_text(encoding="utf-8", errors="replace")
        for item in modules
        if item.is_file()
    )
    configs = [
        item["local_path"]
        for item in task["local_files"]
        if item["role"] == "config"
    ]
    if not configs:
        return {"task": task_root.name, "error": "package declares no configuration"}
    config = (task_root / configs[0]).read_text(encoding="utf-8", errors="replace")
    # A configuration uses the same comment syntax as a module, and a comment
    # can sit between a keyword and the name it introduces. Read the keyword
    # and the name from the text without comments, or a documented
    # configuration reports that it names no specification.
    config = strip_comments(config)

    init = re.search(r"^\s*INIT\s+([A-Za-z_][A-Za-z0-9_]*)", config, re.MULTILINE)
    step = re.search(r"^\s*NEXT\s+([A-Za-z_][A-Za-z0-9_]*)", config, re.MULTILINE)
    if init and step:
        return {
            "task": task_root.name,
            "init": init.group(1),
            "next": step.group(1),
            "source": "INIT and NEXT in the configuration",
        }
    spec = re.search(
        r"^\s*SPECIFICATION\s+([A-Za-z_][A-Za-z0-9_]*)", config, re.MULTILINE
    )
    if spec is None:
        return {
            "task": task_root.name,
            "error": "configuration names no INIT/NEXT pair and no SPECIFICATION",
        }
    result = resolve(text, spec.group(1))
    result["task"] = task_root.name
    if "error" not in result:
        result["source"] = "SPECIFICATION " + " -> ".join(result.pop("via"))
    return result


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("task", type=Path, nargs="+")
    parser.add_argument("--output", type=Path)


def run(args: argparse.Namespace) -> int:

    records = [propose(item.resolve()) for item in args.task]
    resolved = [item for item in records if "error" not in item]
    for item in records:
        if "error" in item:
            print(f"{item['task']}: REVIEW - {item['error']}")
        else:
            print(f"{item['task']}: init={item['init']} next={item['next']}")
    print(f"\nresolved {len(resolved)} of {len(records)}")
    if args.output:
        args.output.write_text(
            json.dumps(records, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    return 0
