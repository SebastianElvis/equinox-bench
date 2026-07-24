from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import AnyHttpUrl, Field

from tla_agent_bench.models import StrictModel


CATALOG_PATH = Path(__file__).with_name("catalog.yaml")


class DatasetSource(StrictModel):
    source_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    repository: AnyHttpUrl
    license: str = Field(min_length=1)
    role: str = Field(min_length=1)


class SourceCatalog(StrictModel):
    schema_version: str = Field(pattern=r"^\d+\.\d+$")
    sources: list[DatasetSource]


def load_source_catalog(path: Path = CATALOG_PATH) -> SourceCatalog:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    catalog = SourceCatalog.model_validate(payload)
    source_ids = [source.source_id for source in catalog.sources]
    if source_ids != sorted(source_ids):
        raise ValueError("source catalog entries must use source ID order")
    if len(source_ids) != len(set(source_ids)):
        raise ValueError("source catalog contains duplicate source IDs")
    return catalog
