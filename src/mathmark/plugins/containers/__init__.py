"""Academic containers plugin package."""

from __future__ import annotations

from .index import (
    STATEMENT_KINDS,
    academic_containers_plugin,
    csv_table_plugin,
    figure_plugin,
    theorem_plugin,
)

__all__ = [
    "STATEMENT_KINDS",
    "academic_containers_plugin",
    "csv_table_plugin",
    "figure_plugin",
    "theorem_plugin",
]
