from pathlib import Path

import pytest

from edgar_core.config import (
    ConfigError,
    Settings,
    UserAgentError,
    validate_user_agent,
)


def test_defaults() -> None:
    s = Settings.from_env({})
    assert s.user_agent is None
    assert s.rate_limit_rps == 8.0
    assert s.offline is False
    assert s.cache_freshness_seconds == 86_400
    assert s.cache_dir == Path(".edgar_cache")


def test_env_overrides() -> None:
    s = Settings.from_env(
        {
            "SEC_USER_AGENT": "TestApp test@example.com",
            "EDGAR_CACHE_DIR": "/tmp/c",
            "EDGAR_CACHE_FRESHNESS_SECONDS": "60",
            "EDGAR_RATE_LIMIT_RPS": "2.5",
            "EDGAR_OFFLINE": "true",
            "EDGAR_LOG_FILE": "/tmp/log.jsonl",
            "EDGAR_MAX_RETRIES": "3",
        }
    )
    assert s.cache_dir == Path("/tmp/c")
    assert s.cache_freshness_seconds == 60
    assert s.rate_limit_rps == 2.5
    assert s.offline is True
    assert s.log_file == Path("/tmp/log.jsonl")
    assert s.max_retries == 3
    assert s.require_user_agent() == "TestApp test@example.com"


@pytest.mark.parametrize("rps", ["0", "-1", "10.5", "abc"])
def test_rate_limit_rejected(rps: str) -> None:
    with pytest.raises(ConfigError):
        Settings.from_env({"EDGAR_RATE_LIMIT_RPS": rps})


def test_bad_bool() -> None:
    with pytest.raises(ConfigError):
        Settings.from_env({"EDGAR_OFFLINE": "maybe"})


@pytest.mark.parametrize(
    ("value", "fragment"),
    [
        (None, "not set"),
        ("", "not set"),
        ("   ", "not set"),
        ("TestApp", "no space"),
        ("test@example.com", "no space"),
        ("TestApp contact", "no '@'"),
    ],
)
def test_user_agent_rejected(value: str | None, fragment: str) -> None:
    with pytest.raises(UserAgentError, match=fragment):
        validate_user_agent(value)


def test_user_agent_accepted_and_stripped() -> None:
    assert validate_user_agent("  TestApp test@example.com ") == "TestApp test@example.com"


def test_missing_user_agent_does_not_break_settings_load() -> None:
    s = Settings.from_env({"EDGAR_OFFLINE": "1"})
    with pytest.raises(UserAgentError):
        s.require_user_agent()
