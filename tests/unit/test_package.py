"""Placeholder so pytest collects at least one test in the skeleton."""

import edgar_core


def test_version() -> None:
    assert edgar_core.__version__ == "0.1.0"
