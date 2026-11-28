# pyright: reportMissingTypeStubs=false, reportUnknownVariableType=false
# pyright: reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Verify Axon statement cells and restatement against recorded SEC filings."""

from decimal import Decimal
from pathlib import Path

import pytest
from lxml import html

from edgar_core.fixtures import load_fixture_meta
from tests.unit.conftest import FIXTURES


@pytest.mark.parametrize(
    ("name", "accession", "fact_id", "displayed", "column"),
    [
        (
            "doc_0001069183-25-000019_axon-20241231.htm",
            "0001069183-25-000019",
            "f-99",
            "997,586",
            0,
        ),
        (
            "doc_0001069183-25-000075_axon-20241231.htm",
            "0001069183-25-000075",
            "f-103",
            "1,677,875",
            0,
        ),
        (
            "doc_0001628280-26-011360_axon-20251231.htm",
            "0001628280-26-011360",
            "f-101",
            "1,677,875",
            1,
        ),
    ],
)
def test_statement_row_and_period(
    name: str, accession: str, fact_id: str, displayed: str, column: int
) -> None:
    path = FIXTURES / name
    meta = load_fixture_meta(path)
    assert f"/{accession.replace('-', '')}/" in meta.url
    tree = html.parse(str(path))
    [fact] = tree.xpath(f'//*[@id="{fact_id}"]')
    assert fact.get("name") == "us-gaap:LiabilitiesCurrent"
    assert fact.get("unitref").lower() == "usd"
    assert fact.get("scale") == "3"
    assert fact.text_content().strip() == displayed
    [context] = tree.xpath(f'//*[@id="{fact.get("contextref")}"]')
    assert "2024-12-31" in context.text_content()
    [row] = fact.xpath("ancestor::tr[1]")
    assert "Total current liabilities" in row.text_content()
    facts = row.xpath('.//*[@name="us-gaap:LiabilitiesCurrent"]')
    assert facts[column].get("id") == fact_id
    [table] = row.xpath("ancestor::table[1]")
    assert "December 31" in table.text_content()
    assert "2024" in table.text_content()
    assert Decimal(displayed.replace(",", "")) * 1000 > 0


def test_amendment_restates_current_and_long_term_notes() -> None:
    path: Path = FIXTURES / "doc_0001069183-25-000075_axon-20241231.htm"
    tree = html.parse(str(path))
    text = " ".join(tree.getroot().text_content().split())
    assert "Restatement of Previously Issued Financial Statements" in text
    assert "Notes should have been presented as current liabilities" in text
    [fact] = tree.xpath('//*[@id="f-444"]')
    [row] = fact.xpath("ancestor::tr[1]")
    amounts = [
        x.text_content().strip() for x in row.xpath('.//*[@name="us-gaap:LiabilitiesCurrent"]')
    ]
    assert amounts == ["997,586", "680,289", "1,677,875"]
