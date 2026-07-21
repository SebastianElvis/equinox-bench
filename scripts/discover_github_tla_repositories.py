#!/usr/bin/env python3
"""Find public GitHub repositories that may contain runnable TLA+ models."""

from __future__ import annotations

import argparse
import json
import subprocess
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import yaml


SEARCHES = (
    {
        "id": "primary_language_tla",
        "kind": "repository",
        "max_results": 1000,
        "command": [
            "gh",
            "search",
            "repos",
            "--language",
            "TLA",
        ],
    },
    {
        "id": "tla_module_files",
        "kind": "code",
        "max_results": 700,
        "command": [
            "gh",
            "search",
            "code",
            "MODULE",
            "--extension",
            "tla",
        ],
    },
    {
        "id": "tlc_specification_configs",
        "kind": "code",
        "max_results": 100,
        "command": [
            "gh",
            "search",
            "code",
            "SPECIFICATION",
            "--extension",
            "cfg",
        ],
    },
    {
        "id": "tlc_invariant_configs",
        "kind": "code",
        "max_results": 100,
        "command": [
            "gh",
            "search",
            "code",
            "INVARIANT",
            "--extension",
            "cfg",
        ],
    },
    {
        "id": "tlc_property_configs",
        "kind": "code",
        "max_results": 100,
        "command": [
            "gh",
            "search",
            "code",
            "PROPERTY",
            "--extension",
            "cfg",
        ],
    },
)


class SearchFailed(RuntimeError):
    """A GitHub search failed before it returned usable JSON."""


def run_json(command: list[str]) -> list[dict[str, Any]]:
    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        message = result.stderr.strip().splitlines()[0] if result.stderr.strip() else "unknown error"
        if "API rate limit exceeded" in message:
            message = "github_api_rate_limit"
        raise SearchFailed(message)
    value = json.loads(result.stdout)
    if not isinstance(value, list):
        raise ValueError("GitHub search did not return a list")
    return value


def repository_name(record: dict[str, Any], kind: str) -> str:
    if kind == "repository":
        value = record.get("fullName")
    else:
        repository = record.get("repository")
        value = repository.get("nameWithOwner") if isinstance(repository, dict) else None
    if not isinstance(value, str) or "/" not in value:
        raise ValueError("GitHub result has no repository name")
    return value


def discover(*, limit: int, generated_at: str) -> dict[str, Any]:
    if limit < 1 or limit > 1000:
        raise ValueError("limit must be between 1 and 1000")

    found_by: dict[str, set[str]] = defaultdict(set)
    paths: dict[str, set[str]] = defaultdict(set)
    search_counts: dict[str, int] = {}
    search_errors: dict[str, str] = {}

    for search in SEARCHES:
        query_limit = min(limit, search["max_results"])
        command = [
            *search["command"],
            "--limit",
            str(query_limit),
            "--json",
            (
                "fullName,url,description,isFork,isArchived,license,updatedAt"
                if search["kind"] == "repository"
                else "repository,path,url"
            ),
        ]
        try:
            records = run_json(command)
        except SearchFailed as error:
            search_counts[search["id"]] = 0
            search_errors[search["id"]] = str(error)
            continue
        search_counts[search["id"]] = len(records)
        for record in records:
            name = repository_name(record, search["kind"])
            found_by[name].add(search["id"])
            path = record.get("path")
            if isinstance(path, str):
                paths[name].add(path)

    repositories = [
        {
            "repository": name,
            "url": f"https://github.com/{name}",
            "found_by": sorted(found_by[name]),
            "matched_paths": sorted(paths[name]),
            "status": "discovered_not_admitted",
        }
        for name in sorted(found_by, key=str.casefold)
    ]
    return {
        "schema_version": "1.0",
        "audit_version": "github-tla-repository-discovery-v1",
        "generated_at": generated_at,
        "policy": {
            "discovery_is_not_admission": True,
            "admission_rules": "docs/SOURCE-ADMISSION.md",
            "public_repositories_only": True,
            "max_results_per_search": limit,
            "code_search_budget": {
                "reason": "GitHub allows ten code-search requests per minute",
                "tla_module_files": min(limit, 700),
                "each_config_query": min(limit, 100),
            },
        },
        "searches": [
            {
                "id": search["id"],
                "kind": search["kind"],
                "requested_limit": min(limit, search["max_results"]),
                "result_count": search_counts[search["id"]],
                "status": "failed" if search["id"] in search_errors else "completed",
                **(
                    {"error": search_errors[search["id"]]}
                    if search["id"] in search_errors
                    else {}
                ),
            }
            for search in SEARCHES
        ],
        "summary": {
            "repositories_discovered": len(repositories),
            "repositories_admitted": 0,
            "searches_completed": len(SEARCHES) - len(search_errors),
            "searches_failed": len(search_errors),
        },
        "repositories": repositories,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("registry/github-tla-repository-discovery-v1.yaml"),
    )
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--generated-at", default=date.today().isoformat())
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = discover(limit=args.limit, generated_at=args.generated_at)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        yaml.safe_dump(payload, sort_keys=False, width=100),
        encoding="utf-8",
    )
    print(f"wrote {args.output} ({payload['summary']['repositories_discovered']} repos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
