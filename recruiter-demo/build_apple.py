import hashlib
import json
from decimal import Decimal
from pathlib import Path

from lxml import html

root = Path(__file__).resolve().parent
specs = [
    (
        "annual",
        "doc_0000320193-24-000123_aapl-20240928.htm",
        "f-66",
        "2023-10-01",
        "2024-09-28",
        "391035",
        "0000320193-24-000123",
    ),
    (
        "current",
        "doc_0000320193-25-000073_aapl-20250628.htm",
        "f-61",
        "2024-09-29",
        "2025-06-28",
        "313695",
        "0000320193-25-000073",
    ),
    (
        "prior",
        "doc_0000320193-25-000073_aapl-20250628.htm",
        "f-62",
        "2023-10-01",
        "2024-06-29",
        "296105",
        "0000320193-25-000073",
    ),
]
items = []
for key, filename, fact_id, start, end, expected, accession in specs:
    p = root / "evidence" / filename
    raw = p.read_bytes()
    meta = json.loads(Path(str(p) + ".meta.json").read_text(encoding="utf-8"))
    if (
        hashlib.sha256(raw).hexdigest() != meta["sha256"]
        or len(raw) != meta["size"]
        or meta["status"] != 200
        or accession.replace("-", "") not in meta["url"]
    ):
        raise ValueError("Invalid provenance: " + filename)
    tree = html.fromstring(raw)
    fact = tree.xpath("//*[@id=$id]", id=fact_id)[0]
    context = tree.xpath("//*[@id=$id]", id=fact.get("contextref"))[0]
    if (
        fact.get("name") != "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax"
        or fact.get("unitref") != "usd"
        or fact.get("scale") != "6"
        or start not in context.text_content()
        or end not in context.text_content()
        or "Total net sales" not in fact.xpath("ancestor::tr[1]")[0].text_content()
    ):
        raise ValueError("Unexpected fact context: " + fact_id)
    value = Decimal(fact.text_content().replace(",", ""))
    if value != Decimal(expected):
        raise ValueError("Unexpected value: " + fact_id)
    items.append(
        {
            "key": key,
            "value": str(value),
            "start": start,
            "end": end,
            "accession": accession,
            "url": meta["url"],
            "fact_id": fact_id,
            "sha256": meta["sha256"],
        }
    )
ltm = Decimal(items[0]["value"]) + Decimal(items[1]["value"]) - Decimal(items[2]["value"])
if ltm != Decimal("408625"):
    raise ValueError("LTM calculation mismatch")
out = {
    "company": "Apple Inc.",
    "measure": "Total net sales",
    "units": "USD millions",
    "period_end": "2025-06-28",
    "ltm": str(ltm),
    "inputs": items,
}
(root / "public/demo/apple-review.json").write_text(
    json.dumps(out, indent=2) + "\n", encoding="utf-8"
)
print("Apple LTM: $" + str(ltm) + " million; inputs and filing provenance verified")
