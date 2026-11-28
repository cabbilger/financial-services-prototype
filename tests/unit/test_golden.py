"""Golden-value loader. Skips while the maintainer has not entered any values."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from edgar_core.provenance import Result
from edgar_core.tools import ToolContext
from edgar_core.tools.facts import get_fact_series
from tests.golden.loader import GOLDEN_PATH, load_golden_values
from tests.unit.conftest import Harness, recorded_handler


def test_golden_values_file_is_valid() -> None:
    values = load_golden_values()
    if not values:
        pytest.skip(f"no golden values entered yet in {GOLDEN_PATH.name}")
    ciks = {v.cik for v in values}
    assert all(len(c) == 10 for c in ciks)


def test_loader_accepts_complete_entry_and_rejects_partial(tmp_path: Path) -> None:
    # Synthetic, obviously fake data used only to exercise the loader; not a golden value.
    entry = """
golden_values:
  - company: "Example Co"
    cik: "1"
    item: "revenue"
    tag: "us-gaap:Revenues"
    unit: "USD"
    period_start: ""
    period_end: "2000-12-31"
    expected_value: "1"
    source_accession: "0000000001-00-000001"
    source_document_url: "https://www.sec.gov/Archives/edgar/data/1/000000000100000001/x.htm"
    page_or_section: "n/a"
    verified_by: "test"
    verified_on: "2000-01-01"
"""
    p = tmp_path / "g.yaml"
    p.write_text(entry)
    [v] = load_golden_values(p)
    assert v.cik == "0000000001"
    assert v.period_start is None

    p.write_text(entry.replace('    verified_by: "test"\n', ""))
    with pytest.raises(ValidationError):
        load_golden_values(p)


def test_empty_template_loads_as_empty(tmp_path: Path) -> None:
    p = tmp_path / "g.yaml"
    p.write_text("# only comments\ngolden_values: []\n")
    assert load_golden_values(p) == []


def test_golden_engine_values_and_accessions(harness: Harness) -> None:
    values = load_golden_values()
    if not values:
        pytest.skip("maintainer-verified golden values pending")
    for golden in values:
        accession_path = golden.source_accession.replace("-", "")
        assert f"/{accession_path}/" in golden.source_document_url
        period_type = "instant" if golden.period_start is None else "duration"
        result = get_fact_series(
            golden.cik,
            golden.tag,
            golden.unit,
            period_type,
            ctx=ToolContext(client=harness.client(recorded_handler())),
        )
        assert isinstance(result, Result), result
        matches = [
            p
            for p in result.value.points
            if (p.period_start, p.period_end) == (golden.period_start, golden.period_end)
        ]
        assert len(matches) == 1
        point = matches[0]
        observed = {
            (point.first_reported_value, point.first_reported_accession),
            (point.value, point.accession),
        }
        assert (golden.expected_value, golden.source_accession) in observed
