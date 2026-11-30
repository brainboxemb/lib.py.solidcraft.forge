"""Provide the historical configuration authoring compatibility facade.

Inputs: typed frontend configuration values.
Outputs: historical import names plus stable replay row identity.
Lifecycle: Compatibility facade; semantic lowering lives in backend owners.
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
