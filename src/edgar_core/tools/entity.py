"""resolve_entity: ticker, CIK or company name -> CIK with ranked candidates."""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from edgar_core.models.tickers import TickerExchangeEntry, TickerExchangeMap
from edgar_core.provenance import NotFound, Provenance, Result
from edgar_core.tools.base import ToolContext
from edgar_core.urls import IdentifierError, normalize_cik, ticker_exchange_map_url

MatchKind = Literal["ticker", "cik", "name_exact", "name_prefix", "name_contains"]

# Lower rank sorts first.
_RANK: dict[MatchKind, int] = {
    "ticker": 0,
    "cik": 0,
    "name_exact": 1,
    "name_prefix": 2,
    "name_contains": 3,
}
MAX_CANDIDATES = 10

# Corporate-form words ignored when comparing names ("Apple Inc." == "apple").
_SUFFIXES = frozenset(
    {
        "inc",
        "incorporated",
        "corp",
        "corporation",
        "co",
        "company",
        "ltd",
        "limited",
        "plc",
        "llc",
        "lp",
        "sa",
        "nv",
        "ag",
        "the",
    }
)
_NON_ALNUM = re.compile(r"[^a-z0-9]+")


class ResolveEntityInput(BaseModel):
    query: str = Field(min_length=1, description="Ticker (AAPL, BRK.B), CIK, or company name.")


class EntityCandidate(BaseModel):
    model_config = ConfigDict(frozen=True)

    cik: str = Field(description="10-digit zero-padded CIK.")
    name: str
    tickers: list[str]
    exchanges: list[str | None] = Field(description="Exchange per ticker, same order as tickers.")
    match: MatchKind


class ResolveEntityOutput(BaseModel):
    model_config = ConfigDict(frozen=True)

    query: str
    ambiguous: bool = Field(
        description="True when more than one candidate shares the best match rank."
    )
    candidates: list[EntityCandidate] = Field(description="Best first, at most 10.")


class _Company:
    __slots__ = ("cik", "exchanges", "name", "tickers")

    def __init__(self, cik: str, name: str) -> None:
        self.cik = cik
        self.name = name
        self.tickers: list[str] = []
        self.exchanges: list[str | None] = []


def normalize_ticker(value: str) -> str:
    """Upper-case and map class separators to the SEC's dash form (BRK.B, BRK/B -> BRK-B)."""
    return re.sub(r"[./\s]+", "-", value.strip().upper())


def raw_name_tokens(value: str) -> list[str]:
    return [t for t in _NON_ALNUM.split(value.lower()) if t]


def name_tokens(value: str) -> list[str]:
    """Name tokens with corporate-form words removed (unless that would leave nothing)."""
    tokens = raw_name_tokens(value)
    return [t for t in tokens if t not in _SUFFIXES] or tokens


def group_by_cik(entries: Iterable[TickerExchangeEntry]) -> dict[str, _Company]:
    """Group ticker-map rows (one per ticker) into one record per CIK, preserving row order."""
    companies: dict[str, _Company] = {}
    for e in entries:
        c = companies.get(e.cik)
        if c is None:
            c = companies[e.cik] = _Company(e.cik, e.name)
        c.tickers.append(e.ticker)
        c.exchanges.append(e.exchange)
    return companies


def rank_candidates(query: str, companies: Iterable[_Company]) -> list[tuple[MatchKind, _Company]]:
    q = query.strip()
    q_ticker = normalize_ticker(q)
    q_tokens = name_tokens(q)
    # A query made only of corporate-form words ("corp", "the company") keeps them, so compare
    # it against unstripped company names; otherwise it could never match anything.
    tokenize = raw_name_tokens if all(t in _SUFFIXES for t in q_tokens) else name_tokens
    q_cik: str | None = None
    if q.isdigit():
        try:
            q_cik = normalize_cik(q)
        except IdentifierError:
            q_cik = None

    found: list[tuple[MatchKind, _Company]] = []
    for c in companies:
        kind: MatchKind | None = None
        if q_cik is not None and c.cik == q_cik:
            kind = "cik"
        elif q_ticker in (normalize_ticker(t) for t in c.tickers):
            kind = "ticker"
        elif q_tokens:
            c_tokens = tokenize(c.name)
            if c_tokens == q_tokens:
                kind = "name_exact"
            elif c_tokens[: len(q_tokens)] == q_tokens:
                kind = "name_prefix"
            elif all(t in c_tokens for t in q_tokens):
                kind = "name_contains"
        if kind is not None:
            found.append((kind, c))
    found.sort(key=lambda kc: (_RANK[kc[0]], len(kc[1].name), kc[1].name, kc[1].cik))
    return found


def resolve_entity(query: str, *, ctx: ToolContext) -> Result[ResolveEntityOutput] | NotFound:
    """Resolve a ticker, CIK, or company name to an SEC registrant.

    Use this first whenever you have a ticker or company name and need a CIK for other tools.
    Matching, best first: exact ticker (class shares like BRK.B are accepted) or exact CIK;
    then company name ignoring case, punctuation and corporate suffixes (exact, then prefix, then
    all-words-contained). Returns up to 10 candidates. If `ambiguous` is true, do not pick one
    silently: ask the user or use more context. Only companies in the SEC ticker map (those with
    a listed ticker) are covered; returns NotFound otherwise.
    """
    q = query.strip()
    url = ticker_exchange_map_url()
    if not q:
        return NotFound(reason="Empty query", urls_consulted=[])
    resp = ctx.client.get(url)
    companies = group_by_cik(TickerExchangeMap.model_validate_json(resp.body).entries())
    ranked = rank_candidates(q, companies.values())
    if not ranked:
        return NotFound(
            reason=(
                f"No ticker, CIK or company name in the SEC ticker map matches {q!r}. "
                "Registrants without a listed ticker are not in this map."
            ),
            urls_consulted=[url],
        )
    top = ranked[:MAX_CANDIDATES]
    best_rank = _RANK[top[0][0]]
    ambiguous = sum(1 for k, _ in ranked if _RANK[k] == best_rank) > 1
    candidates = [
        EntityCandidate(
            cik=c.cik, name=c.name, tickers=c.tickers, exchanges=c.exchanges, match=kind
        )
        for kind, c in top
    ]
    return Result[ResolveEntityOutput](
        value=ResolveEntityOutput(query=q, ambiguous=ambiguous, candidates=candidates),
        provenance=[_prov(url, resp.retrieved_at, c.cik) for c in candidates],
    )


def _prov(url: str, retrieved_at: datetime, cik: str) -> Provenance:
    return Provenance(url=url, retrieved_at=retrieved_at, cik=cik)
