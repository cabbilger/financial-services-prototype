"""get_document_text (Phase 1A: signature only)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from edgar_core.provenance import NotFound, Result
from edgar_core.tools.base import ToolContext


class GetDocumentTextInput(BaseModel):
    url: str = Field(description="URL of a filing document under https://www.sec.gov/Archives/.")
    section: str | None = Field(
        default=None,
        description="Optional section, e.g. '10-K Item 7', '10-Q Item 2', '8-K Item 2.02'.",
    )


class GetDocumentTextOutput(BaseModel):
    url: str
    section: str | None
    text: str
    char_start: int = Field(description="Offset of `text` within the full converted document.")
    char_end: int
    total_chars: int


def get_document_text(
    url: str, section: str | None = None, *, ctx: ToolContext
) -> Result[GetDocumentTextOutput] | NotFound:
    """Return the plain text of a filing document, or one section of it.

    Character offsets refer to the full converted text, so quotes can be cited exactly. If a
    requested section cannot be located, returns NotFound rather than the whole document.
    Figures in documents may be non-GAAP; they are not XBRL facts.
    """
    raise NotImplementedError("get_document_text is implemented in Phase 1B")
