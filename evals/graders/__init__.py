"""Deterministic grading for structured finance evaluation answers."""

from dataclasses import dataclass
from decimal import Decimal

from evals.models import Answer, Case, Criterion

GRADER_VERSION = "1.0.0"
SCALES = {"base": 1, "thousand": 1_000, "million": 1_000_000, "billion": 1_000_000_000}


@dataclass(frozen=True)
class Result:
    criterion_id: str
    passed: bool


def _check(criterion: Criterion, actual: Answer, expected: Answer) -> bool:
    match criterion.field:
        case "value":
            if actual.value is None or expected.value is None:
                return actual.value is None and expected.value is None
            if actual.unit != expected.unit or actual.scale is None or expected.scale is None:
                return False
            difference = abs(
                actual.value * Decimal(SCALES[actual.scale])
                - expected.value * Decimal(SCALES[expected.scale])
            )
            return difference <= criterion.tolerance_base
        case "unit":
            return actual.unit == expected.unit
        case "period":
            return actual.period == expected.period
        case "source_ids":
            return set(actual.source_ids) == set(expected.source_ids)
        case "statement":
            return " ".join(actual.statement.split()).casefold() == (
                " ".join(expected.statement.split()).casefold()
            )
        case "attribute":
            assert criterion.attribute is not None
            key = criterion.attribute
            return (
                key in actual.attributes
                and type(actual.attributes[key]) is type(expected.attributes[key])
                and actual.attributes[key] == expected.attributes[key]
            )


def grade(case: Case, answer: Answer) -> list[Result]:
    """Return one decision per deterministic criterion, leaving judged criteria pending."""
    return [
        Result(criterion.id, _check(criterion, answer, case.gold_answer))
        for criterion in case.rubric
        if criterion.mode == "deterministic"
    ]
