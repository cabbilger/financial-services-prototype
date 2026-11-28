"""Shared tool plumbing: execution context and the tool registry entry type."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel

from edgar_core.http import EdgarClient


@dataclass(frozen=True)
class ToolContext:
    """Dependencies a tool needs at run time. Not exposed to the model."""

    client: EdgarClient


@dataclass(frozen=True)
class ToolSpec:
    """A model-facing tool: name, docstring, input/output schemas and implementation.

    `func` takes the input model's fields as keyword arguments plus `ctx`, and returns
    `Result[output_model] | NotFound`.
    """

    name: str
    input_model: type[BaseModel]
    output_model: type[BaseModel]
    func: Callable[..., Any]
    implemented: bool

    @property
    def description(self) -> str:
        return (self.func.__doc__ or "").strip()
