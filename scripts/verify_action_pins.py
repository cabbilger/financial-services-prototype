"""Verify that every SHA-pinned GitHub Action matches the release tag named in its comment.

A pin like `uses: owner/repo/path@<sha> # v1.2.3` must resolve: tag v1.2.3 of owner/repo points to
<sha>. This catches typos, fabricated SHAs, and comments that drifted from the real pin.

Usage: GITHUB_TOKEN=... python scripts/verify_action_pins.py [.github/workflows]
Exit code 1 on any mismatch. Read-only; calls only api.github.com.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

PIN = re.compile(r"uses:\s*([\w.-]+/[\w.-]+)(?:/[\w./-]+)?@([0-9a-f]{40})\s*#\s*(\S+)")
API = "https://api.github.com"


def _get(path: str) -> dict[str, object]:
    req = urllib.request.Request(f"{API}{path}", headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        data: dict[str, object] = json.load(resp)
        return data


def tag_commit(repo: str, tag: str) -> str:
    ref = _get(f"/repos/{repo}/git/ref/tags/{tag}")
    obj = ref["object"]
    assert isinstance(obj, dict)
    sha, kind = str(obj["sha"]), str(obj["type"])  # pyright: ignore[reportUnknownArgumentType]
    while kind == "tag":  # annotated tag: dereference to the commit
        inner = _get(f"/repos/{repo}/git/tags/{sha}")["object"]
        assert isinstance(inner, dict)
        sha, kind = str(inner["sha"]), str(inner["type"])  # pyright: ignore[reportUnknownArgumentType]
    return sha


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else ".github/workflows")
    pins: set[tuple[str, str, str]] = set()
    for wf in sorted(root.glob("*.y*ml")):
        pins.update(PIN.findall(wf.read_text(encoding="utf-8")))
    if not pins:
        print("no pinned actions found", file=sys.stderr)
        return 1
    bad = 0
    for repo, sha, tag in sorted(pins):
        actual = tag_commit(repo, tag)
        ok = actual == sha
        bad += not ok
        print(
            f"{'OK      ' if ok else 'MISMATCH'} {repo}@{tag} pinned={sha[:12]} tag={actual[:12]}"
        )
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
