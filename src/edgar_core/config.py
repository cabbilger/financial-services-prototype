"""Settings loaded from the environment.

`SEC_USER_AGENT` is required for any network call, but not for loading settings: offline mode
and cache-only use work without it. The check happens in `Settings.require_user_agent()`, which
the HTTP client calls before every network request.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

ENV_USER_AGENT = "SEC_USER_AGENT"
ENV_CACHE_DIR = "EDGAR_CACHE_DIR"
ENV_CACHE_FRESHNESS = "EDGAR_CACHE_FRESHNESS_SECONDS"
ENV_RATE_LIMIT = "EDGAR_RATE_LIMIT_RPS"
ENV_OFFLINE = "EDGAR_OFFLINE"
ENV_LOG_FILE = "EDGAR_LOG_FILE"
ENV_MAX_RETRIES = "EDGAR_MAX_RETRIES"
ENV_TIMEOUT = "EDGAR_TIMEOUT_SECONDS"
ENV_LEDGER_PATH = "EDGAR_LEDGER_PATH"

DEFAULT_CACHE_DIR = Path(".edgar_cache")
DEFAULT_LOG_FILE = Path(".edgar_cache") / "requests.jsonl"
DEFAULT_LEDGER_PATH = Path("data") / "ledger.duckdb"
DEFAULT_CACHE_FRESHNESS_SECONDS = 86_400
DEFAULT_RATE_LIMIT_RPS = 8.0
# The SEC's published fair-access ceiling. Configuration may lower the rate, never exceed this.
SEC_MAX_RPS = 10.0

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off", ""}


class ConfigError(ValueError):
    """Raised when an environment setting is invalid."""


class UserAgentError(RuntimeError):
    """Raised when a network call is attempted without a valid SEC_USER_AGENT."""


def validate_user_agent(value: str | None) -> str:
    """Return the stripped User-Agent, or raise `UserAgentError` with a clear message.

    The SEC requires a declared User-Agent of the form "AppName contact@email". A value is
    rejected if it is missing, has no space, or has no "@".
    """
    hint = (
        f"Set {ENV_USER_AGENT} to 'AppName contact@email' "
        "(see https://www.sec.gov/os/accessing-edgar-data)."
    )
    if value is None or not value.strip():
        raise UserAgentError(f"{ENV_USER_AGENT} is not set; refusing to call the SEC. {hint}")
    ua = value.strip()
    if " " not in ua:
        raise UserAgentError(f"{ENV_USER_AGENT} is malformed (no space). {hint}")
    if "@" not in ua:
        raise UserAgentError(f"{ENV_USER_AGENT} is malformed (no '@' contact). {hint}")
    return ua


def _parse_bool(name: str, raw: str) -> bool:
    v = raw.strip().lower()
    if v in _TRUE:
        return True
    if v in _FALSE:
        return False
    raise ConfigError(f"{name} must be a boolean (1/0, true/false), got {raw!r}")


def _parse_float(name: str, raw: str) -> float:
    try:
        return float(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a number, got {raw!r}") from exc


def _parse_int(name: str, raw: str) -> int:
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer, got {raw!r}") from exc


class Settings(BaseModel):
    """Runtime settings. Build with `Settings.from_env()` or directly in tests."""

    model_config = ConfigDict(frozen=True)

    user_agent: str | None = None
    cache_dir: Path = DEFAULT_CACHE_DIR
    cache_freshness_seconds: int = Field(default=DEFAULT_CACHE_FRESHNESS_SECONDS, ge=0)
    rate_limit_rps: float = Field(default=DEFAULT_RATE_LIMIT_RPS, gt=0, le=SEC_MAX_RPS)
    offline: bool = False
    log_file: Path = DEFAULT_LOG_FILE
    max_retries: int = Field(default=5, ge=0, le=10)
    timeout_seconds: float = Field(default=30.0, gt=0)
    ledger_path: Path = DEFAULT_LEDGER_PATH

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        """Read settings from `env` (defaults to `os.environ`)."""
        e = os.environ if env is None else env
        kwargs: dict[str, object] = {"user_agent": e.get(ENV_USER_AGENT)}
        if (v := e.get(ENV_CACHE_DIR)) is not None:
            kwargs["cache_dir"] = Path(v)
        if (v := e.get(ENV_CACHE_FRESHNESS)) is not None:
            kwargs["cache_freshness_seconds"] = _parse_int(ENV_CACHE_FRESHNESS, v)
        if (v := e.get(ENV_RATE_LIMIT)) is not None:
            kwargs["rate_limit_rps"] = _parse_float(ENV_RATE_LIMIT, v)
        if (v := e.get(ENV_OFFLINE)) is not None:
            kwargs["offline"] = _parse_bool(ENV_OFFLINE, v)
        if (v := e.get(ENV_LOG_FILE)) is not None:
            kwargs["log_file"] = Path(v)
        if (v := e.get(ENV_MAX_RETRIES)) is not None:
            kwargs["max_retries"] = _parse_int(ENV_MAX_RETRIES, v)
        if (v := e.get(ENV_TIMEOUT)) is not None:
            kwargs["timeout_seconds"] = _parse_float(ENV_TIMEOUT, v)
        if (v := e.get(ENV_LEDGER_PATH)) is not None:
            kwargs["ledger_path"] = Path(v)
        try:
            return cls.model_validate(kwargs)
        except ValueError as exc:
            raise ConfigError(str(exc)) from exc

    def require_user_agent(self) -> str:
        """Return the validated User-Agent or raise `UserAgentError`."""
        return validate_user_agent(self.user_agent)
