import hashlib
from pathlib import Path

import httpx
import pytest

from edgar_core.fixtures import FixtureError, load_fixture_meta, record_fixture
from tests.unit.conftest import Harness

URL = "https://www.sec.gov/files/company_tickers.json"


def test_records_body_and_meta(harness: Harness, tmp_path: Path) -> None:
    out = tmp_path / "fx"
    out.mkdir()
    client = harness.client(lambda _: httpx.Response(200, content=b'{"0":1}'))
    path = record_fixture(
        URL, "tickers.json", settings=harness.settings(), directory=out, client=client
    )
    assert path.read_bytes() == b'{"0":1}'
    meta = load_fixture_meta(path)
    assert meta.url == URL
    assert meta.status == 200
    assert meta.sha256 == hashlib.sha256(b'{"0":1}').hexdigest()
    assert harness.requests[0].headers["User-Agent"]


@pytest.mark.parametrize(
    "url",
    ["http://www.sec.gov/x", "https://example.com/x", "https://sec.gov.evil.com/x"],
)
def test_rejects_non_sec_urls(harness: Harness, tmp_path: Path, url: str) -> None:
    with pytest.raises(FixtureError, match=r"sec.gov"):
        record_fixture(url, "x.json", settings=harness.settings(), directory=tmp_path)


@pytest.mark.parametrize("name", ["../x.json", "a/b.json", "", ".hidden", "x.meta.json"])
def test_rejects_unsafe_names(harness: Harness, tmp_path: Path, name: str) -> None:
    with pytest.raises(FixtureError, match="name"):
        record_fixture(URL, name, settings=harness.settings(), directory=tmp_path)


def test_refuses_offline_and_overwrite(harness: Harness, tmp_path: Path) -> None:
    with pytest.raises(FixtureError, match="EDGAR_OFFLINE"):
        record_fixture(URL, "a.json", settings=harness.settings(offline=True), directory=tmp_path)
    (tmp_path / "a.json").write_text("{}")
    with pytest.raises(FixtureError, match="--force"):
        record_fixture(URL, "a.json", settings=harness.settings(), directory=tmp_path)
    with pytest.raises(FixtureError, match="does not exist"):
        record_fixture(URL, "a.json", settings=harness.settings(), directory=tmp_path / "missing")
