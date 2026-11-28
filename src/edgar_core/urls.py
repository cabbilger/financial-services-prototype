"""Identifier normalization and EDGAR URL builders.

Conventions:
- CIK: 10-digit zero-padded on data.sec.gov (`CIK0000320193`), unpadded in Archives paths
  (`/Archives/edgar/data/320193/...`).
- Accession: stored dashed (`0000320193-24-000123`); undashed in Archives paths.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import date
from urllib.parse import quote, urlencode

WWW = "https://www.sec.gov"
DATA = "https://data.sec.gov"
EFTS = "https://efts.sec.gov"

_DIGITS = re.compile(r"\d+")
_ACCESSION_DASHED = re.compile(r"\d{10}-\d{2}-\d{6}")
_ACCESSION_UNDASHED = re.compile(r"\d{18}")
_TAXONOMY = re.compile(r"[a-z][a-z0-9-]*")
_TAG = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# A frames URL unit is one path segment. Ratio units are written `NUM-per-DEN` in the URL
# (`USD-per-shares`) although responses report them as `NUM/DEN` (`USD/shares`).
_UNIT = re.compile(r"[A-Za-z0-9_]+(?:-per-[A-Za-z0-9_]+)?")
_UNIT_RATIO = re.compile(r"([A-Za-z0-9_]+)\s*/\s*([A-Za-z0-9_]+)")
_FRAME_PERIOD = re.compile(r"CY\d{4}(?:Q[1-4]I?)?")
_SUBMISSIONS_FILE = re.compile(r"CIK\d{10}-submissions-\d{3}\.json")

CIK_MAX = 9_999_999_999


class IdentifierError(ValueError):
    """Raised for malformed CIKs, accession numbers, or URL components."""


# ---------------------------------------------------------------------------
# CIK


def _cik_int(value: int | str) -> int:
    if isinstance(value, bool):
        raise IdentifierError(f"CIK must be an int or digit string, got {value!r}")
    if isinstance(value, int):
        n = value
    else:
        s = value.strip()
        if not _DIGITS.fullmatch(s):
            raise IdentifierError(f"CIK must contain only digits, got {value!r}")
        if len(s) > 10:
            raise IdentifierError(f"CIK has more than 10 digits: {value!r}")
        n = int(s)
    if not 1 <= n <= CIK_MAX:
        raise IdentifierError(f"CIK out of range (1..{CIK_MAX}): {value!r}")
    return n


def normalize_cik(value: int | str) -> str:
    """Return the 10-digit zero-padded CIK used by data.sec.gov."""
    return f"{_cik_int(value):010d}"


def cik_unpadded(value: int | str) -> str:
    """Return the CIK without leading zeros, as used in Archives paths."""
    return str(_cik_int(value))


# ---------------------------------------------------------------------------
# Accession numbers


def normalize_accession(value: str) -> str:
    """Return the dashed accession form `##########-##-######`.

    Accepts the dashed form or the 18-digit undashed form. Anything else is rejected.
    """
    s = value.strip()
    if _ACCESSION_DASHED.fullmatch(s):
        return s
    if _ACCESSION_UNDASHED.fullmatch(s):
        return f"{s[:10]}-{s[10:12]}-{s[12:]}"
    raise IdentifierError(
        f"Malformed accession number {value!r}; expected ##########-##-###### or 18 digits"
    )


def accession_undashed(value: str) -> str:
    """Return the 18-digit undashed accession form used in Archives paths."""
    return normalize_accession(value).replace("-", "")


# ---------------------------------------------------------------------------
# Component validation


def _check(pattern: re.Pattern[str], value: str, what: str) -> str:
    if not pattern.fullmatch(value):
        raise IdentifierError(f"Invalid {what}: {value!r}")
    return value


def validate_frame_period(period: str) -> str:
    """Validate a frames period: `CY2024` (annual), `CY2024Q4` (quarter), `CY2024Q4I` (instant)."""
    return _check(_FRAME_PERIOD, period, "frame period (CY####, CY####Q#, CY####Q#I)")


# ---------------------------------------------------------------------------
# Builders


def ticker_map_url() -> str:
    return f"{WWW}/files/company_tickers.json"


def ticker_exchange_map_url() -> str:
    return f"{WWW}/files/company_tickers_exchange.json"


def submissions_url(cik: int | str) -> str:
    return f"{DATA}/submissions/CIK{normalize_cik(cik)}.json"


def submissions_file_url(name: str) -> str:
    """URL of an additional submissions file listed in `filings.files[].name`."""
    return f"{DATA}/submissions/{_check(_SUBMISSIONS_FILE, name, 'submissions file name')}"


def companyfacts_url(cik: int | str) -> str:
    return f"{DATA}/api/xbrl/companyfacts/CIK{normalize_cik(cik)}.json"


def companyconcept_url(cik: int | str, taxonomy: str, tag: str) -> str:
    tax = _check(_TAXONOMY, taxonomy, "taxonomy")
    t = _check(_TAG, tag, "tag")
    return f"{DATA}/api/xbrl/companyconcept/CIK{normalize_cik(cik)}/{tax}/{t}.json"


def normalize_frame_unit(unit: str) -> str:
    """Return the unit as a frames URL path segment.

    Accepts the response form `USD/shares` and the URL form `USD-per-shares`, and returns the
    URL form. Verified 2026-11-28: `.../USD-per-shares/CY2023.json` returns 200, while a literal
    `USD/shares` or `USD%2Fshares` returns 404 (`tests/fixtures`, `docs/fixtures.md`).
    """
    u = unit.strip()
    if m := _UNIT_RATIO.fullmatch(u):
        u = f"{m.group(1)}-per-{m.group(2)}"
    return _check(_UNIT, u, "unit (for example 'USD', 'shares', 'USD/shares', 'USD-per-shares')")


def frames_url(taxonomy: str, tag: str, unit: str, period: str) -> str:
    """Frames URL. `unit` may be `USD/shares` or `USD-per-shares`; see `normalize_frame_unit`."""
    tax = _check(_TAXONOMY, taxonomy, "taxonomy")
    t = _check(_TAG, tag, "tag")
    u = normalize_frame_unit(unit)
    p = validate_frame_period(period)
    return f"{DATA}/api/xbrl/frames/{tax}/{t}/{u}/{p}.json"


def filing_directory_url(cik: int | str, accession: str) -> str:
    """Archive directory for a filing (trailing slash)."""
    return f"{WWW}/Archives/edgar/data/{cik_unpadded(cik)}/{accession_undashed(accession)}/"


def filing_index_json_url(cik: int | str, accession: str) -> str:
    return filing_directory_url(cik, accession) + "index.json"


FTS_PAGE_SIZE = 100
FTS_MAX_TOTAL = 10_000


def full_text_search_url(
    query: str,
    *,
    forms: Iterable[str] | None = None,
    start: date | None = None,
    end: date | None = None,
    cik: int | str | None = None,
    offset: int = 0,
) -> str:
    """EDGAR full-text search URL (`efts.sec.gov/LATEST/search-index`).

    The parameters are undocumented by the SEC. Their behavior was verified against recorded
    responses on 2026-11-28 (`tests/unit/test_recorded_edgar_behavior.py`):

    - `startdt` and `enddt` filter only when **both** are sent; either alone is silently ignored,
      so this builder requires both or neither.
    - `ciks` must be 10-digit zero-padded; an unpadded CIK silently matches nothing. The CIK is
      always padded here.
    - `forms` is a comma-separated OR list, and each form also matches its amendments (`8-K`
      returns `8-K/A`). Callers that need exact forms must filter hits on `form`.
    - Results come in pages of up to 100 (`from` = `offset`); `total` is capped at 10000.

    The query string is encoded with `%20` for spaces and literal commas, matching the recorded
    URLs exactly.
    """
    if not query.strip():
        raise IdentifierError("Full-text search query must not be empty")
    if (start is None) != (end is None):
        raise IdentifierError(
            "Full-text search needs both start and end dates or neither: EDGAR silently ignores "
            "a date range with only one bound"
        )
    if start is not None and end is not None and start > end:
        raise IdentifierError(f"start {start} is after end {end}")
    if offset < 0 or offset >= FTS_MAX_TOTAL:
        raise IdentifierError(f"offset must be in [0, {FTS_MAX_TOTAL}), got {offset}")
    params: list[tuple[str, str]] = [("q", query)]
    if forms:
        form_list = [f.strip() for f in forms if f.strip()]
        if form_list:
            params.append(("forms", ",".join(form_list)))
    if start is not None and end is not None:
        params += [
            ("dateRange", "custom"),
            ("startdt", start.isoformat()),
            ("enddt", end.isoformat()),
        ]
    if cik is not None:
        params.append(("ciks", normalize_cik(cik)))
    if offset:
        params.append(("from", str(offset)))
    return f"{EFTS}/LATEST/search-index?{urlencode(params, quote_via=quote, safe=',')}"
