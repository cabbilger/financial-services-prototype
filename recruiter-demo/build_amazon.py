"""Build an Amazon FY2024 FCF snapshot from the recorded 10-K, entirely offline."""

import hashlib
import json
from decimal import Decimal
from pathlib import Path

from lxml import html

root = Path(__file__).resolve().parent
filing = root / "evidence" / "doc_0001018724-25-000004_amzn-20241231.htm"
meta = json.loads(filing.with_name(filing.name + ".meta.json").read_text(encoding="utf-8"))
raw = filing.read_bytes()
if hashlib.sha256(raw).hexdigest() != meta["sha256"] or len(raw) != meta["size"]:
    raise ValueError("Recorded filing does not match its provenance")
if meta["status"] != 200 or "000101872425000004" not in meta["url"]:
    raise ValueError("Unexpected filing provenance")

tables = html.fromstring(raw).xpath("//table")
titles = [
    "Free cash flow",
    "Free cash flow less principal repayments of finance leases and financing obligations",
    "Free cash flow less equipment finance leases and principal repayments "
    "of all other finance leases and financing obligations",
]
results = {}
for label in titles:
    matches = []
    for table in tables:
        rows = table.xpath(".//tr")
        head = " ".join(" ".join(r.text_content().split()) for r in rows[:4])
        if "Year Ended December 31" not in head or "2023" not in head or "2024" not in head:
            continue
        row_labels = [
            " ".join(cells[0].text_content().split())
            for row in rows
            if (cells := row.xpath("./td|./th"))
        ]
        if label == titles[0] and any(x in row_labels for x in titles[1:]):
            continue
        for row in rows:
            cells = [" ".join(c.text_content().split()) for c in row.xpath("./td|./th")]
            if cells and cells[0] == label:
                numbers = [x for x in cells[1:] if x and x != "$"]
                if len(numbers) != 2:
                    raise ValueError("Unexpected filing columns for " + label)
                matches.append(numbers[1])
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous filing row: " + label)
    results[label] = int(Decimal(matches[0].replace(",", "")))

expected = [38219, 35507, 36211]
if list(results.values()) != expected:
    raise ValueError("Filing values differ from the reviewed case")
if Decimal(115877) - Decimal(77658) != Decimal(results[titles[0]]):
    raise ValueError("Cash flow reconciliation failed")
if Decimal(results[titles[0]]) - Decimal(2043) - Decimal(669) != Decimal(results[titles[1]]):
    raise ValueError("Lease repayments reconciliation failed")
if Decimal(results[titles[0]]) - Decimal(572) - Decimal(767) - Decimal(669) != Decimal(
    results[titles[2]]
):
    raise ValueError("Equipment lease reconciliation failed")

payload = {
    "company": "Amazon.com, Inc.",
    "period_start": "2024-01-01",
    "period_end": "2024-12-31",
    "unit": "USD millions",
    "accession": "0001018724-25-000004",
    "source_url": meta["url"],
    "filing_sha256": meta["sha256"],
    "location": "Item 7, Non-GAAP Financial Measures, year ended December 31, 2024 column",
    "measures": [
        {"id": key, "label": label, "amount": results[label]}
        for key, label in zip(["basic", "repayments", "equipment"], titles, strict=False)
    ],
    "inputs": {
        "operating_cash_flow": 115877,
        "cash_capex": -77658,
        "lease_principal": -2043,
        "financing_principal": -669,
        "equipment_leases": -572,
        "other_lease_principal": -767,
    },
    "candidate": {"measure_id": "basic", "amount": results[titles[0]]},
    "requested_measure_id": "repayments",
}
payload["evidence_sha256"] = hashlib.sha256(
    json.dumps(payload, sort_keys=True).encode()
).hexdigest()
(root / "public" / "demo" / "amazon-review.json").write_text(
    json.dumps(payload, indent=2) + "\n", encoding="utf-8"
)
print("Amazon evidence generated from recorded filing:", payload["evidence_sha256"])
