import hashlib
import json
from pathlib import Path

from lxml import html

root = Path(__file__).resolve().parent
specs = [
    (
        "salesforce-period",
        "doc_0001108524-25-000006_crm-20250131.htm",
        "000110852425000006",
        "Total revenues",
        ["37,895", "34,857", "3,038", "9"],
        ["Fiscal Year Ended January 31", "2025", "2024", "(in millions)"],
        "2025-01-31",
        "USD millions",
        37895,
        34857,
    ),
    (
        "jpmorgan-period",
        "doc_0000019617-25-000270_R55.htm",
        "000001961725000270",
        "Net interest income",
        ["92,583", "89,267", "66,710"],
        ["Year ended December 31", "2024", "2023", "(in millions)"],
        "2024-12-31",
        "USD millions",
        92583,
        89267,
    ),
    (
        "tsmc-currency",
        "doc_0001193125-25-083423_d896993d20f.htm",
        "000119312525083423",
        "Net revenue",
        ["2,263,891", "2,161,736", "2,894,308", "88,268", "33.9"],
        ["For the year ended December 31", "2022", "2023", "2024", "NT$", "US$", "(in millions"],
        "2024-12-31",
        "NT$ millions",
        2894308,
        88268,
    ),
]
result = {}
for id, filename, accession, label, expected, headers, period, unit, value, candidate in specs:
    p = root / "evidence" / filename
    raw = p.read_bytes()
    meta = json.loads(Path(str(p) + ".meta.json").read_text(encoding="utf-8"))
    if (
        hashlib.sha256(raw).hexdigest() != meta["sha256"]
        or len(raw) != meta["size"]
        or meta["status"] != 200
        or accession not in meta["url"]
    ):
        raise ValueError("Invalid provenance " + filename)
    doc = html.fromstring(raw)
    matches = []
    for row in doc.xpath("//tr"):
        cells = [" ".join(c.text_content().split()) for c in row.xpath("./td|./th")]
        if not cells or cells[0] != label:
            continue
        numbers = [cell for cell in cells[1:] if cell in expected]
        table = row.xpath("ancestor::table[1]")[0]
        header = " ".join(" ".join(x.text_content().split()) for x in table.xpath(".//tr")[:5])
        if numbers == expected and all(x.lower() in header.lower() for x in headers):
            matches.append(header)
    if len(matches) != 1:
        raise ValueError(f"{id}: expected one matching row and header, found {len(matches)}")
    result[id] = {
        "amount": value,
        "candidate": candidate,
        "period": period,
        "unit": unit,
        "source": meta["url"],
        "accession": accession,
        "sha256": meta["sha256"],
        "row": label,
        "header": matches[0],
    }
# Verify the same JPMorgan amounts in the complete 10-K, in addition to the cited SEC rendering.
main = root / "evidence/doc_0000019617-25-000270_jpm-20241231.htm"
raw = main.read_bytes()
meta = json.loads(Path(str(main) + ".meta.json").read_text(encoding="utf-8"))
if (
    hashlib.sha256(raw).hexdigest() != meta["sha256"]
    or len(raw) != meta["size"]
    or meta["status"] != 200
    or "000001961725000270/jpm-20241231.htm" not in meta["url"]
):
    raise ValueError("Invalid JPMorgan 10-K provenance")
tree = html.fromstring(raw)
matched = False
for row in tree.xpath("//tr"):
    cells = [" ".join(c.text_content().split()) for c in row.xpath("./td|./th")]
    if not cells or cells[0] != "Net interest income":
        continue
    values = [c for c in cells[1:] if c in ("92,583", "89,267", "66,710")]
    head = " ".join(
        " ".join(r.text_content().split())
        for r in row.xpath("ancestor::table[1]")[0].xpath(".//tr")[:5]
    )
    if values == ["92,583", "89,267", "66,710"] and all(
        x in head for x in ("2024", "2023", "2022", "(in millions)")
    ):
        matched = True
if not matched:
    raise ValueError("JPMorgan 10-K row or period not found")
result["jpmorgan-period"]["filing_url"] = meta["url"]
result["jpmorgan-period"]["filing_sha256"] = meta["sha256"]
(root / "public/demo/benchmark-evidence.json").write_text(
    json.dumps(result, indent=2) + "\n", encoding="utf-8"
)
print("Verified three benchmark source rows, periods, units and fixture hashes")
