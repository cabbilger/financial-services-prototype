"""Agent tool interface. Only `resolve_entity` is implemented in Phase 1A."""

from edgar_core.tools.base import ToolContext, ToolSpec
from edgar_core.tools.documents import (
    GetDocumentTextInput,
    GetDocumentTextOutput,
    get_document_text,
)
from edgar_core.tools.entity import ResolveEntityInput, ResolveEntityOutput, resolve_entity
from edgar_core.tools.facts import (
    GetFactSeriesInput,
    GetFactSeriesOutput,
    GetFrameInput,
    GetFrameOutput,
    get_fact_series,
    get_frame,
)
from edgar_core.tools.filings import (
    GetFilingInput,
    GetFilingOutput,
    ListFilingsInput,
    ListFilingsOutput,
    get_filing,
    list_filings,
)
from edgar_core.tools.ledger_query import QueryLedgerInput, QueryLedgerOutput, query_ledger
from edgar_core.tools.offering import GetOfferingInput, GetOfferingOutput, get_offering
from edgar_core.tools.search import SearchFullTextInput, SearchFullTextOutput, search_full_text

TOOLS: tuple[ToolSpec, ...] = (
    ToolSpec("resolve_entity", ResolveEntityInput, ResolveEntityOutput, resolve_entity, True),
    ToolSpec("list_filings", ListFilingsInput, ListFilingsOutput, list_filings, False),
    ToolSpec("get_filing", GetFilingInput, GetFilingOutput, get_filing, False),
    ToolSpec(
        "get_document_text",
        GetDocumentTextInput,
        GetDocumentTextOutput,
        get_document_text,
        False,
    ),
    ToolSpec(
        "search_full_text", SearchFullTextInput, SearchFullTextOutput, search_full_text, False
    ),
    ToolSpec("get_fact_series", GetFactSeriesInput, GetFactSeriesOutput, get_fact_series, False),
    ToolSpec("get_frame", GetFrameInput, GetFrameOutput, get_frame, False),
    ToolSpec("get_offering", GetOfferingInput, GetOfferingOutput, get_offering, False),
    ToolSpec("query_ledger", QueryLedgerInput, QueryLedgerOutput, query_ledger, False),
)

__all__ = [
    "TOOLS",
    "ToolContext",
    "ToolSpec",
    "get_document_text",
    "get_fact_series",
    "get_filing",
    "get_frame",
    "get_offering",
    "list_filings",
    "query_ledger",
    "resolve_entity",
    "search_full_text",
]
