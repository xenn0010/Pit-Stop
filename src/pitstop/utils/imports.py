"""Utility helpers for dynamic imports."""

from __future__ import annotations

import importlib
from typing import Any, TypeVar

T = TypeVar("T")


def load_symbol(path: str) -> T:
    """Load a dotted-path symbol dynamically."""
    module_name, _, attr = path.rpartition(".")
    if not module_name:
        raise ImportError(f"Invalid import path: {path}")
    module = importlib.import_module(module_name)
    try:
        return getattr(module, attr)
    except AttributeError as exc:
        raise ImportError(f"Symbol {attr} not found in module {module_name}") from exc
