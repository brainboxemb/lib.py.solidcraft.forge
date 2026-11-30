"""Compatibility exports for typed configuration authoring.

Inputs: typed configuration metadata from `frontend.configuration`.
Outputs: historical import aliases plus the stable replay row variable helper.
Lifecycle: Thin compatibility facade; configuration lowering is backend-owned.
"""
import hashlib

from .frontend.configuration import (
    _Configuration,
    _ParameterColumn,
    _ParameterDrive,
    _SuppressionColumn,
    _configuration_column,
    _configure_model,
)


def _row_variable(name):
    """Return one stable replay identity for an authored configuration row."""
    digest = hashlib.sha256(name.encode("utf-8")).hexdigest()[:12]
    return f"$config_row_{digest}"


__all__ = [
    "_Configuration",
    "_ParameterColumn",
    "_ParameterDrive",
    "_SuppressionColumn",
    "_configuration_column",
    "_configure_model",
    "_row_variable",
]
