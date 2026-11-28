"""EDGAR behavior that Phase 1B relies on, pinned to recorded responses (CLAUDE.md rule 8).

Each test states one observed fact about a real response. If the SEC changes behavior and a
fixture is re-recorded, the failing test names exactly which assumption broke.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from typing import Any

import pytest

from edgar_core.fixtures import load_fixture_meta
from tests.unit.conftest import FIXTURES


def load(name: str) -> Any:
    return json.loads((FIXTURES / name).read_bytes())


def hits(name: str) -> list[dict[str, Any]]:
    return [h["_source"] | {"_id": h["_id"]} for h in load(name)["hits"]["hits"]]


# --- full-text search parameters ---------------------------------------------------------


def test_fts_date_range_filters_when_both_bounds_given() -> None:
    d = load("fts_item402_8k_2024q1.json")
    dates = [h["file_date"] for h in hits("fts_item402_8k_2024q1.json")]
    assert d["hits"]["total"] == {"value": 68, "relation": "eq"}
    assert len(dates) == 68  # one page holds up to 100 hits
    assert min(dates) >= "2024-01-01"
    assert max(dates) <= "2024-03-31"


def test_fts_start_date_alone_is_silently_ignored() -> None:
    """A builder must never send only one of startdt/enddt."""
    d = load("fts_item402_8k_startdt_only.json")
    dates = [h["file_date"] for h in hits("fts_item402_8k_startdt_only.json")]
    assert d["hits"]["total"] == {"value": 10000, "relation": "gte"}  # capped at 10000
    assert min(dates) < "2024-01-01"  # filter not applied


def test_fts_forms_filter_includes_amendments() -> None:
    forms = Counter(h["form"] for h in hits("fts_item402_8k_2024q1.json"))
    assert set(forms) == {"8-K", "8-K/A"}  # forms=8-K also returns 8-K/A


def test_fts_ciks_must_be_zero_padded() -> None:
    padded = load("fts_item402_ciks_padded.json")["hits"]
    unpadded = load("fts_item402_ciks_unpadded.json")["hits"]
    assert padded["total"]["value"] > 0
    assert {c for h in padded["hits"] for c in h["_source"]["ciks"]} == {"0000730272"}
    assert unpadded["total"] == {"value": 0, "relation": "eq"}  # silent zero, not an error


def test_fts_comma_separated_forms_are_ored() -> None:
    # Probed 2026-11-28 for this CIK: forms=8-K gave 7 hits, forms=S-1 gave 6.
    d = load("fts_item402_forms_or.json")
    forms = Counter(h["root_forms"][0] for h in hits("fts_item402_forms_or.json"))
    assert d["hits"]["total"]["value"] == 13
    assert set(forms) == {"8-K", "S-1"}


def test_fts_hit_shape() -> None:
    h = hits("fts_item402_8k_2024q1.json")[0]
    adsh, filename = h["_id"].split(":")
    assert adsh == h["adsh"]
    assert re.fullmatch(r"\d{10}-\d{2}-\d{6}", adsh)
    assert filename
    assert {"ciks", "form", "root_forms", "file_date", "display_names", "items", "sics"} <= set(h)
    assert all(re.fullmatch(r"\d{10}", c) for c in h["ciks"])


# --- frames ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "uom", "instant"),
    [
        (
            "frames_ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost_USD_CY2023.json",
            "USD",
            False,
        ),
        ("frames_InventoryLIFOReserve_USD_CY2023Q4I.json", "USD", True),
        (
            "frames_IncomeLossFromDiscontinuedOperationsNetOfTaxPerBasicShare_USD-per-shares_CY2023.json",
            "USD/shares",
            False,
        ),
        ("frames_Revenues_USD_CY2023Q4.json", "USD", False),
    ],
)
def test_frames_shape(name: str, uom: str, instant: bool) -> None:
    d = load(name)
    assert {"taxonomy", "tag", "ccp", "uom", "label", "description", "pts", "data"} <= set(d)
    assert d["uom"] == uom
    assert d["pts"] == len(d["data"])
    for p in d["data"]:
        assert {"accn", "cik", "entityName", "end", "val"} <= set(p)
        assert ("start" not in p) is instant


def test_frames_per_share_url_uses_dash_per_form() -> None:
    """The URL unit is `USD-per-shares`; the response reports `USD/shares`. (A literal
    `USD/shares` or `USD%2Fshares` in the URL returned 404 when probed on 2026-11-28.)"""
    name = (
        "frames_IncomeLossFromDiscontinuedOperationsNetOfTaxPerBasicShare"
        "_USD-per-shares_CY2023.json"
    )
    meta = load_fixture_meta(FIXTURES / name)
    assert "/USD-per-shares/" in meta.url
    assert load(name)["uom"] == "USD/shares"


def test_annual_frame_includes_52_53_week_years() -> None:
    d = load(
        "frames_ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost_USD_CY2023.json"
    )
    assert any(p["start"] != "2023-01-01" for p in d["data"])  # calendar-aligned, approximate


# --- company concept, restatements, tag conflicts ---------------------------------------


def _occurrences(name: str, start: str | None, end: str) -> list[dict[str, Any]]:
    facts = load(name)["units"]["USD"]
    return [f for f in facts if f.get("start") == start and f["end"] == end]


def test_restatement_first_vs_last_reported_repligen() -> None:
    occ = sorted(
        _occurrences(
            "companyconcept_CIK0000730272_RevenueFromContractWithCustomerIncludingAssessedTax.json",
            "2023-01-01",
            "2023-12-31",
        ),
        key=lambda f: f["filed"],
    )
    assert (occ[0]["val"], occ[0]["form"]) == (638764000, "10-K")  # first reported
    assert (occ[1]["val"], occ[1]["form"], occ[1]["accn"]) == (
        632362000,
        "10-K/A",
        "0000950170-24-127842",
    )
    assert occ[-1]["val"] == 632362000  # last reported


def test_restatement_instant_reclassification_axon() -> None:
    occ = {
        f["accn"]: f["val"]
        for f in _occurrences(
            "companyconcept_CIK0001069183_LiabilitiesCurrent.json", None, "2024-12-31"
        )
    }
    assert occ["0001069183-25-000019"] == 997586000  # original 10-K
    assert occ["0001069183-25-000075"] == 1677875000  # 10-K/A


def test_revenue_tag_conflict_adm() -> None:
    """ADM reports both `Revenues` and a contract-with-customers tag for the same period with
    different values: the case that needs a conflict flag rather than a silent pick."""

    def latest(name: str) -> int:
        occ = _occurrences(name, "2022-01-01", "2022-12-31")
        return max(occ, key=lambda f: f["filed"])["val"]

    revenues = latest("companyconcept_CIK0000007084_Revenues.json")
    contract = latest(
        "companyconcept_CIK0000007084_RevenueFromContractWithCustomerExcludingAssessedTax.json"
    )
    assert (revenues, contract) == (101556000000, 27606000000)


def test_revenue_tags_overlap_briefly_and_agree_repligen() -> None:
    """Repligen used `Revenues` until early 2018 and the contract-with-customers tag after;
    the two overlap for a few 2017-2018 periods with identical values."""

    def latest_by_period(name: str) -> dict[tuple[str | None, str], int]:
        out: dict[tuple[str | None, str], dict[str, Any]] = {}
        for f in load(name)["units"]["USD"]:
            k = (f.get("start"), f["end"])
            if k not in out or f["filed"] > out[k]["filed"]:
                out[k] = f
        return {k: f["val"] for k, f in out.items()}

    rev = latest_by_period("companyconcept_CIK0000730272_Revenues.json")
    con = latest_by_period(
        "companyconcept_CIK0000730272_RevenueFromContractWithCustomerIncludingAssessedTax.json"
    )
    overlap = set(rev) & set(con)
    assert len(overlap) == 9
    assert all(rev[k] == con[k] for k in overlap)
    assert max(end for _, end in rev) == "2018-03-31"
    assert max(end for _, end in con) > "2025-01-01"


def test_revenue_tag_changes_over_time_axon() -> None:
    old = load("companyconcept_CIK0001069183_SalesRevenueNet.json")["units"]["USD"]
    new = load(
        "companyconcept_CIK0001069183_RevenueFromContractWithCustomerExcludingAssessedTax.json"
    )["units"]["USD"]
    assert max(f["end"] for f in old) < max(f["end"] for f in new)


def test_cash_flow_10q_facts_are_year_to_date_apple() -> None:
    facts = load("companyconcept_CIK0000320193_NetCashProvidedByUsedInOperatingActivities.json")
    q3 = [f for f in facts["units"]["USD"] if f["form"] == "10-Q" and f["fp"] == "Q3"]
    assert q3
    # Q3 10-Q cash flow covers about nine months, not one quarter.
    from datetime import date

    spans = {(date.fromisoformat(f["end"]) - date.fromisoformat(f["start"])).days for f in q3}
    assert all(250 <= s <= 280 for s in spans), spans


def test_per_share_unit_key_apple() -> None:
    units = load("companyconcept_CIK0000320193_EarningsPerShareBasic.json")["units"]
    assert list(units) == ["USD/shares"]


def test_concept_shape() -> None:
    d = load("companyconcept_CIK0000320193_Assets.json")
    assert {"cik", "taxonomy", "tag", "label", "description", "entityName", "units"} <= set(d)
    assert all("start" not in f for f in d["units"]["USD"])  # balance sheet: instant


# --- SIC codes for the bank/insurer revenue rule -----------------------------------------


@pytest.mark.parametrize(
    ("name", "sic"),
    [
        (
            "submissions_CIK0000726601.json",
            "6022",
        ),  # Capital City Bank Group: state commercial bank
        (
            "submissions_CIK0001681206.json",
            "6331",
        ),  # NI Holdings: fire, marine & casualty insurance
        ("submissions_CIK0000730272.json", "2836"),  # Repligen
        ("submissions_CIK0001069183.json", "3480"),  # Axon
        ("submissions_CIK0000007084.json", "2070"),  # ADM
    ],
)
def test_sic_codes(name: str, sic: str) -> None:
    s = load(name)
    assert s["sic"] == sic
    assert s["fiscalYearEnd"] == ("1231" if sic not in ("6022", "6331") else s["fiscalYearEnd"])


# --- documents -------------------------------------------------------------------------


def _html(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8", errors="replace")


def test_10k_has_one_hidden_ix_header() -> None:
    h = _html("doc_0000320193-26-000026_aapl-20260926.htm")
    assert h.count("<ix:header") == 1
    assert "ix:nonFraction" in h  # inline XBRL


def test_10k_item_headings_appear_in_toc_then_body() -> None:
    h = _html("doc_0000320193-26-000026_aapl-20260926.htm")
    text = re.sub(r"(?s)<ix:header>.*?</ix:header>", "", h)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&#160;|&nbsp;|\s+", " ", text)
    for heading in ("Item 1A.", "Item 7.", "Item 8."):
        pos = [m.start() for m in re.finditer(re.escape(heading), text)]
        assert len(pos) == 2, heading  # table of contents + body
        assert pos[1] - pos[0] > 20000, heading


def test_old_8k_is_plain_html_with_entity_spacing() -> None:
    h = _html("doc_0001193125-16-556520_d325078d8k.htm")
    assert "ix:" not in h  # not inline XBRL
    assert "Item&nbsp;2.02" in h  # headings use &nbsp; between word and number


def test_earnings_exhibit_contains_non_gaap() -> None:
    assert (
        len(re.findall(r"(?i)non-gaap", _html("doc_0001069183-25-000074_axon-20250507xex991.htm")))
        > 10
    )


# --- Form D / Form C -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "name",
    [
        "formd_0001956091-25-000005_primary_doc.xml",
        "formd_0000948708-25-000018_primary_doc.xml",
        "formc_0001062993-25-015444_primary_doc.xml",
    ],
)
def test_offering_xml_root_and_no_dtd(name: str) -> None:
    x = (FIXTURES / name).read_text(encoding="utf-8")
    assert "<edgarSubmission" in x
    assert "<!DOCTYPE" not in x
    assert "<!ENTITY" not in x


def test_form_c_also_has_pdf_but_xml_is_primary() -> None:
    idx = load("filing_index_0001062993-25-015444.json")
    names = {i["name"] for i in idx["directory"]["item"]}
    assert {"primary_doc.xml", "formc.pdf"} <= names
