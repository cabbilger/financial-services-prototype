import json
import re
import sqlite3
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_campaign_tags_are_worker_configuration():
    config = tomllib.loads((ROOT / "wrangler.toml").read_text(encoding="utf-8-sig"))
    tags = json.loads(config["vars"]["CAMPAIGN_TAGS"])
    assert len(tags) == len(set(tags)) == 24
    assert "zz-test" in tags
    assert all(re.fullmatch(r"[a-z0-9-]{1,20}", tag) for tag in tags)


def test_database_only_has_the_approved_event_columns():
    db = sqlite3.connect(":memory:")
    db.executescript((ROOT / "migrations" / "0001_initial.sql").read_text(encoding="utf-8-sig"))
    tagged = {row[1] for row in db.execute("PRAGMA table_info(tagged)")}
    untagged = {row[1] for row in db.execute("PRAGMA table_info(untagged)")}
    assert tagged == {"hour", "page", "tag"}
    assert untagged == {"hour", "site", "page", "referrer", "country", "organization", "device"}


def _load(name):
    return tomllib.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def test_production_origins_are_exactly_the_two_sites():
    # stress.burkebilger.com stays only until its 301 to liquidity.burkebilger.com is verified.
    origins = json.loads(_load("wrangler.toml")["vars"]["ALLOWED_ORIGINS"])
    assert origins == {
        "https://liquidity.burkebilger.com": "stress",
        "https://stress.burkebilger.com": "stress",
        "https://evals.burkebilger.com": "workbench",
    }
    raw = (ROOT / "wrangler.toml").read_text(encoding="utf-8-sig")
    assert not re.search(r"localhost|127\.0\.0\.1|http://", raw)


def test_dev_config_is_separate_and_matches_production_allowlists():
    prod, dev = _load("wrangler.toml"), _load("wrangler.dev.toml")
    assert dev["name"] != prod["name"]
    assert dev["name"].endswith("-dev")
    assert dev["d1_databases"][0]["database_name"] != prod["d1_databases"][0]["database_name"]
    assert "routes" not in dev
    assert "route" not in dev
    assert dev["workers_dev"] is False
    for key in ("PAGE_PATHS", "CAMPAIGN_TAGS"):
        assert json.loads(dev["vars"][key]) == json.loads(prod["vars"][key])
