"""Repository security policy, enforced as tests so CI fails on regressions. See SECURITY.md."""

from __future__ import annotations

import re
import subprocess
import tomllib
from pathlib import Path
from typing import Any, cast

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.y*ml"))
SHA_PIN = re.compile(r"^[\w.-]+/[\w.-]+(/[\w./-]+)?@[0-9a-f]{40}$")


def _yaml(path: Path) -> dict[Any, Any]:
    data: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data  # pyright: ignore[reportUnknownVariableType]


def _pyproject() -> dict[str, Any]:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


def _trigger_names(triggers: object) -> set[str]:
    if isinstance(triggers, dict | list):
        keys: list[Any] = list(cast("dict[Any, Any] | list[Any]", triggers))
        return {str(k) for k in keys}
    return {str(triggers)}


def test_workflows_exist() -> None:
    assert WORKFLOWS


@pytest.mark.parametrize("wf", WORKFLOWS, ids=lambda p: p.name)
def test_actions_pinned_to_full_sha(wf: Path) -> None:
    uses = re.findall(r"^\s*-?\s*uses:\s*([^\s#]+)", wf.read_text(encoding="utf-8"), re.M)
    assert uses
    unpinned = [u for u in uses if not u.startswith("./") and not SHA_PIN.match(u)]
    assert not unpinned, f"actions must be pinned to a 40-char commit SHA: {unpinned}"


@pytest.mark.parametrize("wf", WORKFLOWS, ids=lambda p: p.name)
def test_least_privilege_and_safe_triggers(wf: Path) -> None:
    data = _yaml(wf)
    assert data.get("permissions") == {"contents": "read"}, "top-level permissions: contents: read"
    triggers: Any = data.get(True) or data.get("on")  # YAML 1.1 parses bare `on` as True
    names = _trigger_names(triggers)
    assert names <= {
        "push",
        "pull_request",
        "workflow_dispatch",
        "schedule",
        "branch_protection_rule",
    }, names
    # Ignore comments so the policy notes in the workflow header don't trip the check.
    code = "\n".join(line.split("#", 1)[0] for line in wf.read_text(encoding="utf-8").splitlines())
    assert "secrets." not in code, "CI must not use secrets"
    assert "pull_request_target" not in code


@pytest.mark.parametrize("wf", WORKFLOWS, ids=lambda p: p.name)
def test_checkout_does_not_persist_credentials(wf: Path) -> None:
    jobs: dict[str, Any] = _yaml(wf)["jobs"]
    for job in jobs.values():
        for step in job.get("steps", []):
            if str(step.get("uses", "")).startswith("actions/checkout@"):
                assert step.get("with", {}).get("persist-credentials") is False


def test_ci_uses_locked_installs_and_audit() -> None:
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "uv sync --locked" in text
    assert "uv lock --check" in text
    assert re.search(r"pip-audit==\d", text)


def test_direct_dependencies_pinned_exactly() -> None:
    pp = _pyproject()
    deps: list[str] = list(pp["project"]["dependencies"])
    for group in pp.get("dependency-groups", {}).values():
        deps += [d for d in group if isinstance(d, str)]
    deps += pp["build-system"]["requires"]
    loose = [d for d in deps if not re.fullmatch(r"[A-Za-z0-9_.-]+(\[[\w,]+\])?==[\w.]+", d)]
    assert not loose, f"pin direct dependencies with ==: {loose}"


def test_uv_cooldown_and_no_build() -> None:
    uv = _pyproject()["tool"]["uv"]
    assert uv["exclude-newer"] == "7 days"
    assert uv["no-build"] is True


def test_lockfile_committed_and_only_pypi() -> None:
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    for pkg in lock["package"]:
        src = pkg.get("source", {})
        if "registry" in src:
            assert src["registry"] == "https://pypi.org/simple", pkg["name"]
            assert pkg.get("wheels"), f"{pkg['name']} has no wheels (would run a build)"
        else:
            assert pkg["name"] == "edgar-core", f"unexpected non-registry source: {pkg['name']}"


def test_dependabot_cooldown_and_ecosystems() -> None:
    cfg = _yaml(ROOT / ".github" / "dependabot.yml")
    updates: list[dict[str, Any]] = cfg["updates"]
    assert {u["package-ecosystem"] for u in updates} == {"uv", "github-actions"}
    assert all(u["cooldown"]["default-days"] >= 7 for u in updates)


@pytest.mark.parametrize(
    "path", [".env", ".env.local", ".dev.vars", "x.pem", "x.key", "credentials.json"]
)
def test_secret_files_are_gitignored(path: str) -> None:
    r = subprocess.run(["git", "check-ignore", "-q", "--no-index", path], cwd=ROOT, check=False)
    assert r.returncode == 0, f"{path} must be gitignored"


def test_no_secret_like_files_tracked() -> None:
    files = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout.splitlines()
    bad = [f for f in files if re.search(r"(^|/)\.env($|\.)|\.dev\.vars|\.(pem|key|p12|pfx)$", f)]
    assert not bad, f"secret-like files tracked: {bad}"
