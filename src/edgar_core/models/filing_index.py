"""Filing archive `index.json` models.

Shape: `{"directory": {"name": "/Archives/edgar/data/...", "parent-dir": "...",
"item": [{"name", "type", "size", "last-modified"}, ...]}}`.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class DirectoryItem(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    name: str
    type: str | None = None
    size: str | None = Field(default=None, description="As reported; may be empty for folders.")
    last_modified: str | None = Field(default=None, alias="last-modified")


class Directory(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    name: str
    parent_dir: str | None = Field(default=None, alias="parent-dir")
    item: list[DirectoryItem] = Field(default_factory=list[DirectoryItem])


class FilingIndex(BaseModel):
    model_config = ConfigDict(extra="allow")

    directory: Directory
