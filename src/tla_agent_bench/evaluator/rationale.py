from __future__ import annotations

import re
from pathlib import Path

from ..models import TaskSpec

RATIONALE_SECTIONS = (
    "Summary",
    "Why selected",
    "Criteria",
    "Records",
    "Source record",
)
RATIONALE_CRITERIA_LABELS = (
    "**Required behavior.**",
    "**Semantic discriminators.**",
    "**Scope and assumptions.**",
)
RATIONALE_GAPS_LABEL = "**Known gaps.**"
RATIONALE_REFERENCES_LABEL = "**References.**"
REFERENCE_LINK_RE = re.compile(r"https://[^\s)>]+")
RATIONALE_RECORD_ROW_RE = re.compile(
    r"^\|\s*`(?P<property>[a-z_]+)`\s*"
    r"\|\s*`(?P<state>satisfied|not_satisfied|unknown)`\s*\|",
    re.MULTILINE,
)
RATIONALE_RECORDS_START = "<!-- tlacurator:records:start -->"
RATIONALE_RECORDS_END = "<!-- tlacurator:records:end -->"
RATIONALE_GAPS_START = "<!-- tlacurator:gaps:start -->"
RATIONALE_GAPS_END = "<!-- tlacurator:gaps:end -->"
RATIONALE_RECORDS_HEADER = (
    "| Property | State | Explanation |\n"
    "|---|---|---|"
)


def validate_task_rationale(path: Path, task: TaskSpec) -> None:
    if not path.is_file():
        raise ValueError("RATIONALE.md is required")
    text = path.read_text(encoding="utf-8")
    if len(text.strip()) < 300:
        raise ValueError("RATIONALE.md must contain at least 300 characters")
    headings = re.findall(r"^## ([^\n]+)\s*$", text, re.MULTILINE)
    if headings != list(RATIONALE_SECTIONS):
        raise ValueError(
            "RATIONALE.md must use the fixed section order: "
            + ", ".join(RATIONALE_SECTIONS)
        )
    if len(re.findall(r"^# (?!#).+$", text, re.MULTILINE)) != 1:
        raise ValueError("RATIONALE.md must contain exactly one title")
    criteria = re.split(
        r"^## Criteria\s*$",
        text,
        maxsplit=1,
        flags=re.MULTILINE,
    )[1].split("\n## Records", maxsplit=1)[0]
    label_positions = [criteria.find(label) for label in RATIONALE_CRITERIA_LABELS]
    if (
        any(criteria.count(label) != 1 for label in RATIONALE_CRITERIA_LABELS)
        or label_positions != sorted(label_positions)
    ):
        raise ValueError(
            "RATIONALE.md Criteria must use the fixed presentation labels"
        )
    records = re.split(
        r"^## Records\s*$",
        text,
        maxsplit=1,
        flags=re.MULTILINE,
    )[1].split("\n## Source record", maxsplit=1)[0]
    if RATIONALE_GAPS_LABEL not in records:
        raise ValueError(
            "RATIONALE.md Records must contain the Known gaps label"
        )
    source_record = re.split(
        r"^## Source record\s*$",
        text,
        maxsplit=1,
        flags=re.MULTILINE,
    )[1]
    references = source_record.split(RATIONALE_REFERENCES_LABEL, maxsplit=1)
    if len(references) != 2 or not REFERENCE_LINK_RE.search(references[1]):
        raise ValueError(
            "RATIONALE.md References must contain at least one HTTPS source link"
        )
    for marker in (
        RATIONALE_RECORDS_START,
        RATIONALE_RECORDS_END,
        RATIONALE_GAPS_START,
        RATIONALE_GAPS_END,
    ):
        if text.count(marker) != 1:
            raise ValueError(
                f"RATIONALE.md must contain exactly one {marker} marker"
            )
    records_block = text.split(RATIONALE_RECORDS_START, maxsplit=1)[1].split(
        RATIONALE_RECORDS_END,
        maxsplit=1,
    )[0]
    if records_block.strip().count(RATIONALE_RECORDS_HEADER) != 1:
        raise ValueError(
            "RATIONALE.md Records must use the fixed property table"
        )
    matches = list(RATIONALE_RECORD_ROW_RE.finditer(records_block))
    rows = {
        match.group("property"): match.group("state")
        for match in matches
    }
    declared = task.dataset_properties.model_dump(mode="json")
    if (
        [match.group("property") for match in matches] != list(declared)
        or rows != declared
    ):
        raise ValueError(
            "RATIONALE.md Records summary differs from task.yaml "
            "dataset_properties"
        )

