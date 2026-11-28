from datetime import UTC, date, datetime

import pytest
from pydantic import ValidationError

from edgar_core.provenance import NotFound, Provenance, Result, is_found

NOW = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json"


def prov(**kw: object) -> Provenance:
    base: dict[str, object] = {"url": URL, "retrieved_at": NOW, "cik": 320193}
    base.update(kw)
    return Provenance.model_validate(base)


def test_minimal_provenance_normalizes_cik() -> None:
    p = prov()
    assert p.cik == "0000320193"
    assert p.accession is None
    assert p.tag is None


def test_full_xbrl_provenance() -> None:
    p = prov(
        accession="000032019324000123",
        form="10-K",
        filed=date(2024, 11, 1),
        taxonomy="us-gaap",
        tag="Revenues",
        unit="USD",
        period_start=date(2023, 10, 1),
        period_end=date(2024, 9, 28),
        frame="CY2024",
    )
    assert p.accession == "0000320193-24-000123"
    assert p.period_end == date(2024, 9, 28)


@pytest.mark.parametrize(
    "bad",
    [
        {"url": ""},
        {"url": "data.sec.gov/x"},
        {"cik": "abc"},
        {"cik": 0},
        {"cik": None},
        {"accession": "123"},
        {"retrieved_at": datetime(2026, 1, 1)},  # noqa: DTZ001 - deliberately naive
        {"period_start": date(2024, 2, 1), "period_end": date(2024, 1, 1)},
        {"unknown_field": 1},
    ],
)
def test_provenance_rejects(bad: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        prov(**bad)


def test_provenance_is_frozen() -> None:
    p = prov()
    with pytest.raises(ValidationError):
        p.cik = "0000000001"  # type: ignore[misc]


def test_result_requires_provenance() -> None:
    with pytest.raises(ValidationError):
        Result[int](value=1, provenance=[])
    r = Result[int](value=1, provenance=[prov()])
    assert r.value == 1
    assert r.provenance[0].url == URL


def test_result_validates_value_type() -> None:
    with pytest.raises(ValidationError):
        Result[int].model_validate({"value": "not an int", "provenance": [prov()]})


def test_result_json_roundtrip() -> None:
    r = Result[str](value="x", provenance=[prov(tag="Revenues")])
    again = Result[str].model_validate_json(r.model_dump_json())
    assert again == r


def test_not_found() -> None:
    nf = NotFound(reason="no match", urls_consulted=[URL])
    assert nf.urls_consulted == [URL]
    with pytest.raises(ValidationError):
        NotFound(reason="")
    assert NotFound(reason="x").urls_consulted == []


def test_is_found_narrows() -> None:
    outcomes: list[Result[int] | NotFound] = [
        Result[int](value=1, provenance=[prov()]),
        NotFound(reason="none"),
    ]
    assert [is_found(o) for o in outcomes] == [True, False]
