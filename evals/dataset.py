"""Offline dataset loading and publication gating."""

from pathlib import Path

from evals.models import Case

ROOT = Path(__file__).resolve().parent


def load_cases(directory: Path = ROOT / "cases") -> list[Case]:
    """Load the reference set for local grading and maintainer review."""
    return [
        Case.model_validate_json(line)
        for path in sorted(directory.glob("*.jsonl"))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def publishable_cases(cases: list[Case]) -> list[Case]:
    """Restrict published metrics to maintainer-verified records."""
    return [case for case in cases if case.publishable]
