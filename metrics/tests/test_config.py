import json
import re
import sqlite3
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_campaign_tags_are_worker_configuration():
    config = tomllib.loads((ROOT / "wrangler.toml").read_text(encoding="utf-8-sig"))
    tags = json.loads(config["vars"]["CAMPAIGN_TAGS"])
    assert len(tags) == len(set(tags)) == 23
    assert all(re.fullmatch(r"[a-z0-9-]{1,20}", tag) for tag in tags)


def test_database_only_has_the_approved_event_columns():
    db = sqlite3.connect(":memory:")
    db.executescript((ROOT / "schema.sql").read_text(encoding="utf-8-sig"))
    tagged = {row[1] for row in db.execute("PRAGMA table_info(tagged)")}
    untagged = {row[1] for row in db.execute("PRAGMA table_info(untagged)")}
    assert tagged == {"hour", "page", "tag"}
    assert untagged == {"hour", "site", "page", "referrer", "country", "organization", "device"}
