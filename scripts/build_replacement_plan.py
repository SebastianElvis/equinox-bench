#!/usr/bin/env python3
"""Build the quota-preserving source replacement plan."""

from __future__ import annotations

import argparse
import subprocess
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
PROPERTY_AUDIT = "registry/upstream-property-audit-v1.yaml"
CONCURRENCY_AUDIT = "registry/github-audit-concurrency-v1.yaml"
RESEARCH_AUDIT = "registry/github-audit-research-protocols-v1.yaml"
DEFAULT_OUTPUT = ROOT / "registry" / "replacement-plan-v1.yaml"
EXPECTED_REPLACEMENTS = 26

ASSIGNMENTS = {
    "abstract-thread-barrier": {
        "candidate_id": "julia-scheduler-wakeup",
        "audit": CONCURRENCY_AUDIT,
        "why": (
            "It is a production scheduler wakeup protocol with an upstream "
            "finite config, NoLostWakeup, deadlock checking, and a fresh "
            "exhaustive run."
        ),
    },
    "nonblocking-atomic-commit-state-model": {
        "candidate_id": "nbacg-failure-sensitive-atomic-commit",
        "audit": RESEARCH_AUDIT,
        "why": (
            "It preserves the atomic-commit subject while adding configured "
            "agreement, validity, and termination properties."
        ),
    },
    "zookeeper-system-3-7": {
        "candidate_id": "sdp-zero-trust-access-protocol",
        "audit": RESEARCH_AUDIT,
        "why": (
            "It supplies a multi-party coordination and topology-sensitive "
            "access protocol with attacker, NAT, firewall, safety, and liveness "
            "behavior."
        ),
    },
    "zookeeper-zab": {
        "candidate_id": "cf1s-one-step-crash-consensus",
        "audit": RESEARCH_AUDIT,
        "why": (
            "It is a crash-fault consensus protocol with two configured "
            "one-step temporal properties and a complete exhaustive run."
        ),
    },
}


def git_yaml(relative: str) -> dict[str, Any]:
    result = subprocess.run(
        ["git", "show", f"HEAD:{relative}"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    value = yaml.safe_load(result.stdout)
    if not isinstance(value, dict):
        raise ValueError(f"expected YAML mapping: {relative}")
    return value


def accepted_candidates(audit_path: str) -> dict[str, dict[str, Any]]:
    audit = git_yaml(audit_path)
    candidates: dict[str, dict[str, Any]] = {}
    for repository in audit["repositories"]:
        for lineage in repository.get("accepted_lineages", []):
            candidate_id = lineage["id"]
            if candidate_id in candidates:
                raise ValueError(f"duplicate accepted candidate: {candidate_id}")
            candidates[candidate_id] = {
                **lineage,
                "repository": repository["repository"],
                "commit": repository.get("commit"),
                "license": repository.get("license"),
            }
    return candidates


def build(*, generated_at: str) -> dict[str, Any]:
    audit = git_yaml(PROPERTY_AUDIT)
    blockers = [
        task
        for task in audit["tasks"]
        if task["classification"] != "meaningful_property_configured"
    ]
    if len(blockers) != EXPECTED_REPLACEMENTS:
        raise ValueError(
            f"expected {EXPECTED_REPLACEMENTS} replacement slots, got {len(blockers)}"
        )

    candidate_sources = {
        CONCURRENCY_AUDIT: accepted_candidates(CONCURRENCY_AUDIT),
        RESEARCH_AUDIT: accepted_candidates(RESEARCH_AUDIT),
    }
    used_candidates: set[str] = set()
    records: list[dict[str, Any]] = []

    for blocker in blockers:
        assignment = ASSIGNMENTS.get(blocker["task_id"])
        replacement: dict[str, Any] | None = None
        status = "open_source_search_required"
        if assignment:
            candidate_id = assignment["candidate_id"]
            candidate = candidate_sources[assignment["audit"]].get(candidate_id)
            if candidate is None:
                raise ValueError(f"accepted candidate not found: {candidate_id}")
            if candidate["category"] != blocker["category"]:
                raise ValueError(
                    f"{blocker['task_id']}: category mismatch "
                    f"{blocker['category']} != {candidate['category']}"
                )
            if candidate_id in used_candidates:
                raise ValueError(f"candidate assigned twice: {candidate_id}")
            used_candidates.add(candidate_id)
            status = "assigned_for_import"
            replacement = {
                "candidate_id": candidate_id,
                "source_audit": assignment["audit"],
                "repository": candidate["repository"],
                "commit": candidate["commit"],
                "root": candidate["root"],
                "configs": candidate["configs"],
                "properties": candidate["properties"],
                "license": candidate["license"],
                "links": candidate["links"],
                "selection_reason": assignment["why"],
            }

        records.append(
            {
                "slot_task_id": blocker["task_id"],
                "domain": blocker["domain"],
                "category": blocker["category"],
                "blocker": blocker["classification"],
                "blocker_manifest": blocker["manifest_path"],
                "status": status,
                "replacement": replacement,
            }
        )

    open_records = [record for record in records if record["replacement"] is None]
    open_by_category = Counter(record["category"] for record in open_records)
    return {
        "schema_version": "1.0",
        "plan_version": "quota-preserving-replacements-v1",
        "generated_at": generated_at,
        "source_audits": [
            PROPERTY_AUDIT,
            CONCURRENCY_AUDIT,
            RESEARCH_AUDIT,
        ],
        "policy": {
            "preserve_domain_and_category": True,
            "one_independent_lineage_per_slot": True,
            "ready_candidate_requires_full_source_admission": True,
            "unmatched_slots_remain_open": True,
            "no_benchmark_authored_protocol_repair": True,
        },
        "summary": {
            "replacement_slots": len(records),
            "assigned_for_import": len(records) - len(open_records),
            "open_source_search_required": len(open_records),
            "open_by_category": dict(sorted(open_by_category.items())),
        },
        "slots": records,
        "reserves": [
            {
                "candidate_id": "tcp-connection-establishment",
                "category": "reconfiguration_topology_coordination",
                "source_audit": RESEARCH_AUDIT,
                "reason": (
                    "Keep as a reserve until the SDP category review and import "
                    "finish."
                ),
            }
        ],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--generated-at", default=date.today().isoformat())
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    value = build(generated_at=args.generated_at)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        yaml.safe_dump(value, sort_keys=False, width=100),
        encoding="utf-8",
    )
    print(f"wrote {args.output}: {value['summary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
