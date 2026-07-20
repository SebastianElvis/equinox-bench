"""Import the eight selected memory-reclamation breadth artifacts.

This script is intentionally data-only: it prepares artifact manifests from the
frozen selection ledger and delegates all copying and dependency discovery to
the byte-preserving breadth importer.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import yaml

from tla_agent_bench.breadth import import_breadth_task


ROOT = Path(__file__).resolve().parents[1]
SELECTION = ROOT / "registry" / "breadth-selection.yaml"
OUTPUTS = ROOT / "breadth-tasks"
WORK = ROOT / ".tmp-breadth-inputs-reclamation"

SOURCE_METADATA = {
    "phantom-coroutines-rcu": {
        "checkout": Path("/tmp/fvab-phantom-coroutines"),
        "license_identifier": "MIT",
        "license_path": "LICENSE",
        "documents": [
            "Documentation/read_copy_update.md",
            "Phantom.Coroutines/include/Phantom.Coroutines/read_copy_update.h",
        ],
    },
    "kame-pool-reclamation": {
        "checkout": Path("/tmp/fvab-kame"),
        "license_identifier": "Apache-2.0 OR GPL-2.0-or-later",
        "license_path": "kamepoolalloc/LICENSE",
        "documents": [
            "kamepoolalloc/LICENSE-APACHE-2.0",
            "kamepoolalloc/tests/tlaplus/README.md",
            "kamepoolalloc/design/ORPHAN_CHAIN_INTEGRATION.md",
            "kamepoolalloc/tests/cds/cds_seqlock_recycle.c",
        ],
    },
}

RATIONALES = {
    "phantom-read-copy-update-memory-safety": (
        "RCU memory safety",
        "This artifact models a read-copy-update reclamation protocol maintained "
        "beside its C++ implementation.",
        "It is the category's mature anchor: the executable model has public "
        "history since 2023, two upstream TLC scopes, and direct implementation "
        "documentation.",
    ),
    "kame-chunk-allocation": (
        "Chunk allocation and reuse",
        "This artifact models concurrent chunk acquisition in KAME's long-lived "
        "pool allocator.",
        "It exercises allocation, ownership, and reuse interleavings in a real "
        "allocator rather than a benchmark-authored abstraction.",
    ),
    "kame-chunk-claim-publication": (
        "Chunk claim publication",
        "This artifact models the publication protocol used when threads claim "
        "shared allocator chunks.",
        "It isolates a compact but semantically distinct publication race with "
        "an upstream finite TLC configuration.",
    ),
    "kame-chunk-recycle-microscopic": (
        "Microscopic chunk recycling",
        "This artifact models concurrent recycling and stale-read behavior at "
        "the allocator chunk boundary.",
        "It contributes a machine-checkable reclamation failure mode whose "
        "upstream configuration exposes a stale-read witness.",
    ),
    "kame-thread-epoch-seqlock-reclamation": (
        "Thread-epoch reclamation",
        "This artifact models KAME's thread-epoch and sequence-lock based chunk "
        "reclamation protocol.",
        "It adds a multi-phase epoch protocol and a substantially larger "
        "upstream state space than the category's microscopic tasks.",
    ),
    "kame-orphan-chain-adoption": (
        "Orphan-chain adoption",
        "This artifact models ownership transfer when an allocator thread adopts "
        "an orphaned chunk chain.",
        "It tests reclamation across ownership handoff rather than only local "
        "allocation and freeing.",
    ),
    "kame-atomic-shared-orphan-chain": (
        "Atomic shared orphan chain",
        "This artifact models KAME's atomic shared-reference variant of orphan "
        "chain management.",
        "It supplies a distinct upstream synchronization design and a small "
        "exhaustive configuration suitable for early calibration.",
    ),
    "kame-separate-counts-orphan-chain": (
        "Separate-count orphan chain",
        "This artifact models the separate-reference-count path for orphan chain "
        "management.",
        "It is a substantive upstream alternative to atomic shared ownership, "
        "with a finite configuration that distinguishes its transition rules.",
    ),
}


def ensure_checkout(repository: str, revision: str, path: Path) -> None:
    if not (path / ".git").exists():
        subprocess.run(
            ["git", "clone", "--filter=blob:none", repository, str(path)],
            check=True,
        )
    subprocess.run(["git", "fetch", "origin", revision], cwd=path, check=True)
    subprocess.run(["git", "checkout", "--detach", revision], cwd=path, check=True)


def main() -> None:
    selection = yaml.safe_load(SELECTION.read_text(encoding="utf-8"))
    slots = [
        slot
        for slot in selection["slots"]
        if slot.get("category") == "memory_reclamation"
        and slot.get("status") == "selected"
    ]
    if len(slots) != 8:
        raise RuntimeError(f"expected eight selected reclamation slots, got {len(slots)}")

    WORK.mkdir(exist_ok=True)
    for slot in slots:
        source = SOURCE_METADATA[slot["source_id"]]
        ensure_checkout(slot["repository"], slot["revision"], source["checkout"])

        task_id = slot["inventory_root_id"]
        output = OUTPUTS / task_id
        if output.exists():
            print(f"skip existing {task_id}")
            continue

        license_path = source["license_path"]
        inventory = {
            "schema_version": "1.0",
            "task_id": task_id,
            "domain": slot["domain"],
            "category": slot["category"],
            "source": {
                "repository": slot["repository"],
                "commit": slot["revision"],
                "root": slot["executable_path"],
                "configs": slot["config_paths"],
                "documents": source["documents"],
                "module_search_paths": [],
                "license": {
                    "identifier": source["license_identifier"],
                    "url": (
                        f"{slot['repository']}/blob/{slot['revision']}/{license_path}"
                    ),
                    "upstream_path": license_path,
                },
            },
            "local_files": [],
            "prompt_path": "prompt.md",
            "status": "inventoried",
            "notes": (
                "Byte-preserving import from the selected upstream artifact. "
                "Prompt remains unprepared pending an independent prose-sufficiency "
                "audit."
            ),
        }
        inventory_path = WORK / f"{task_id}.yaml"
        inventory_path.write_text(
            yaml.safe_dump(inventory, sort_keys=False), encoding="utf-8"
        )
        _, result = import_breadth_task(
            inventory_path, checkout=source["checkout"], output=output
        )

        title, what, why = RATIONALES[task_id]
        root_url = (
            f"{slot['repository']}/blob/{slot['revision']}/"
            f"{slot['executable_path']}"
        )
        revision_url = f"{slot['repository']}/tree/{slot['revision']}"
        (output / "RATIONALE.md").write_text(
            f"# {title}\n\n"
            f"{what} {why}\n\n"
            f"- Upstream root: [{Path(slot['executable_path']).name}]({root_url})\n"
            f"- Immutable source revision: "
            f"[{slot['revision'][:7]}]({revision_url})\n"
            f"- Artifact maturity: `{slot['artifact_maturity']}`\n\n"
            "The package remains `imported`: its prose has not yet passed the "
            "independent NL reconstruction sufficiency audit.\n",
            encoding="utf-8",
        )
        print(
            f"imported {task_id}: {result['files_verified']} files "
            f"({slot['artifact_maturity']})"
        )


if __name__ == "__main__":
    main()
