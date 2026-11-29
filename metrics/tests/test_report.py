import sqlite3
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def test_report_suppresses_small_untagged_groups_only():
    db = sqlite3.connect(":memory:")
    db.executescript((root / "migrations" / "0001_initial.sql").read_text(encoding="utf-8-sig"))
    db.executemany(
        "INSERT INTO untagged VALUES (?,?,?,?,?,?,?)",
        [(0, "demo", "/", "", "US", "Common", "desktop")] * 5
        + [(0, "demo", "/", "", "CA", "Rare", "mobile")] * 2,
    )
    db.executemany(
        "INSERT INTO tagged VALUES (?,?,?)", [(0, "/", "tag"), (86400000, "/smoke", "zz-test")]
    )
    sql = "\n".join(
        line
        for line in (root / "report.sql").read_text(encoding="utf-8-sig").splitlines()
        if not line.startswith("--")
    )
    statements = [s.strip() for s in sql.split(";") if s.strip()]
    assert list(db.execute(statements[0])) == [("1970-01-01", 8)]
    assert list(db.execute(statements[1])) == [("/", 8)]
    country = dict(db.execute(statements[-2]))
    org = dict(db.execute(statements[-1]))
    tags = list(db.execute(statements[2]))
    assert country == {"US": 5, "Other": 2}
    assert org == {"Common": 5, "Other": 2}
    assert tags == [("tag", "/", 1)]
