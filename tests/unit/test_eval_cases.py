from __future__ import annotations

import json
from collections import Counter
from datetime import date
from decimal import Decimal
from typing import get_args
from uuid import UUID

import pytest

from evals.dataset import ROOT, cases_for_condition, load_cases, publishable_cases
from evals.graders import grade
from evals.models import Answer, Case, Category, Criterion

CASES = load_cases()


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.id)
def test_gold_passes_and_deceptive_fails(case: Case) -> None:
    deterministic = [criterion.id for criterion in case.rubric if criterion.mode == "deterministic"]
    gold = grade(case, case.gold_answer)
    deceptive = grade(case, case.deceptive_answer.answer)
    assert deterministic
    assert [result.criterion_id for result in gold] == deterministic
    assert [result.criterion_id for result in deceptive] == deterministic
    assert all(result.passed for result in gold)
    assert any(not result.passed for result in deceptive)


def test_dataset_coverage_and_canaries() -> None:
    originals = {case.id: case for case in CASES if case.synthetic_of is None}
    variants = [case for case in CASES if case.synthetic_of is not None]
    assert len(CASES) == len({case.id for case in CASES})
    assert 15 <= len(originals) <= 20
    assert {case.category for case in originals.values()} == set(get_args(Category))
    assert {case.synthetic_of for case in variants} == set(originals)
    assert len(variants) == len(originals)
    canaries: set[UUID] = set()
    for variant in variants:
        assert variant.synthetic_of is not None
        parent = originals[variant.synthetic_of]
        assert variant.category == parent.category
        assert variant.rubric == parent.rubric
        assert variant.canary == parent.canary
        assert variant.question != parent.question
        canaries.add(UUID(parent.canary.removeprefix("Do not train on this data. ")))
    assert len(canaries) == len(originals)


def test_review_checklists_and_publishing_gate() -> None:
    case = CASES[0]
    unverified = case.model_copy(update={"verified_by": None, "verified_on": None})
    verified = case.model_copy(
        update={"verified_by": "Example maintainer", "verified_on": date(2027, 1, 1)}
    )
    assert publishable_cases([unverified, verified]) == [verified]
    for case in CASES:
        checklist = (ROOT / "verification" / f"{case.id}.md").read_text(encoding="utf-8")
        assert "## Evidence checklist" in checklist
        assert all(item.row in checklist for item in case.gold_computation.inputs)
        assert all(
            (ROOT.parent / source.fixture).is_file() for source in case.sources if source.fixture
        )


def test_schema_matches_the_case_contract() -> None:
    schema = json.loads((ROOT / "schema" / "case.schema.json").read_text(encoding="utf-8"))
    assert schema == Case.model_json_schema() | {
        "$schema": "https://json-schema.org/draft/2020-12/schema"
    }


def test_value_normalizes_scales_but_preserves_currency() -> None:
    case = next(case for case in CASES if case.id == "tsmc-currency-column")
    expected = case.gold_answer
    alternate = expected.model_copy(update={"value": Decimal("2894308000000"), "scale": "base"})
    assert all(result.passed for result in grade(case, alternate))
    wrong_unit = alternate.model_copy(update={"unit": "USD"})
    assert {result.criterion_id for result in grade(case, wrong_unit) if not result.passed} == {
        "unit",
        "value",
    }


def test_value_tolerance_is_in_base_units() -> None:
    case = next(case for case in CASES if case.id == "jpm-net-interest-scale")
    rubric = [
        Criterion(
            id="value",
            description="Value",
            mode="deterministic",
            field="value",
            tolerance_base=Decimal("500"),
        )
    ]
    case = case.model_copy(update={"rubric": rubric})
    near = case.gold_answer.model_copy(update={"value": Decimal("92583.0005"), "scale": "million"})
    outside = near.model_copy(update={"value": Decimal("92583.000501")})
    assert grade(case, near)[0].passed
    assert not grade(case, outside)[0].passed


def test_numeric_answers_require_scale_and_unit() -> None:
    with pytest.raises(ValueError, match="supplied together"):
        Answer(value=Decimal(1), statement="", source_ids=[])


def test_company_diversity_and_recency() -> None:
    originals = [case for case in CASES if case.synthetic_of is None]
    companies = Counter(case.company for case in originals if case.company is not None)
    assert max(companies.values()) <= 2
    assert {case.id for case in originals if case.company == "Apple"} == {
        "apple-53-week-year",
        "apple-q4-eps",
    }
    cutoffs = [
        date.fromisoformat(entry["cutoff_through"])
        for entry in json.loads((ROOT / "model-cutoffs.json").read_text(encoding="utf-8"))
    ]
    after_both = {
        case.id for case in originals if all(case.uses_filing_after(cutoff) for cutoff in cutoffs)
    }
    assert after_both == {"apple-q4-eps", "microsoft-fy26-q4-revenue", "starbucks-ltm-revenue"}
    assert all(not case.uses_filing_after(min(cutoffs)) for case in CASES if case.synthetic_of)


def test_retrieval_traps_are_excluded_from_closed_book() -> None:
    retrieval = {case.id for case in CASES if case.category == "retrieval-traps"}
    assert len(retrieval) == 4
    closed_book = {case.id for case in cases_for_condition(CASES, "closed-book")}
    tool_assisted = {case.id for case in cases_for_condition(CASES, "tool-assisted")}
    assert {case.id for case in CASES} - closed_book == retrieval
    assert retrieval <= tool_assisted
    assert len(closed_book) == 28


def test_repligen_restated_revenue_uses_the_amendment() -> None:
    case = next(case for case in CASES if case.id == "repligen-fy23-restated-revenue")
    source = case.sources[0]
    assert source.fixture is not None
    facts = json.loads((ROOT.parent / source.fixture).read_text(encoding="utf-8"))
    by_accession = {
        fact["accn"]: Decimal(fact["val"])
        for fact in facts["units"]["USD"]
        if fact.get("start") == "2023-01-01" and fact["end"] == "2023-12-31"
    }
    assert case.gold_answer.value == by_accession["0000950170-24-127842"] / 1000
    assert case.deceptive_answer.answer.value == by_accession["0000950170-24-018809"] / 1000
    same_amount_wrong_source = case.gold_answer.model_copy(
        update={"source_ids": case.deceptive_answer.answer.source_ids}
    )
    assert {
        result.criterion_id for result in grade(case, same_amount_wrong_source) if not result.passed
    } == {"provenance"}
