"""Ticker map models.

- `company_tickers.json`: an object keyed by row index, `{"0": {"cik_str": 320193,
  "ticker": "AAPL", "title": "Apple Inc."}, ...}`.
- `company_tickers_exchange.json`: a column table, `{"fields": ["cik", "name", "ticker",
  "exchange"], "data": [[320193, "Apple Inc.", "AAPL", "Nasdaq"], ...]}`.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, RootModel, field_validator

from edgar_core.urls import normalize_cik


class TickerMapEntry(BaseModel):
    """One row of `company_tickers.json`."""

    model_config = ConfigDict(extra="allow")

    cik_str: int
    ticker: str
    title: str

    @property
    def cik(self) -> str:
        return normalize_cik(self.cik_str)


class TickerMap(RootModel[dict[str, TickerMapEntry]]):
    def entries(self) -> list[TickerMapEntry]:
        return list(self.root.values())


class TickerExchangeEntry(BaseModel):
    """One row of `company_tickers_exchange.json`, with the CIK normalized."""

    model_config = ConfigDict(frozen=True)

    cik: str
    name: str
    ticker: str
    exchange: str | None

    @field_validator("cik", mode="before")
    @classmethod
    def _cik(cls, v: int | str) -> str:
        return normalize_cik(v)


Cell = int | float | str | None

REQUIRED_EXCHANGE_FIELDS = ("cik", "name", "ticker", "exchange")


class TickerExchangeMap(BaseModel):
    model_config = ConfigDict(extra="allow")

    fields: list[str]
    data: list[list[Cell]]

    @field_validator("fields")
    @classmethod
    def _has_fields(cls, v: list[str]) -> list[str]:
        missing = [f for f in REQUIRED_EXCHANGE_FIELDS if f not in v]
        if missing:
            raise ValueError(f"ticker exchange map is missing fields {missing}; got {v}")
        return v

    def entries(self) -> list[TickerExchangeEntry]:
        """Rows as records. Column positions come from `fields`, never assumed."""
        idx = {name: self.fields.index(name) for name in REQUIRED_EXCHANGE_FIELDS}
        return [
            TickerExchangeEntry.model_validate({k: row[i] for k, i in idx.items()})
            for row in self.data
        ]
