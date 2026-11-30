"""Provide the historical configuration authoring compatibility facade.

Inputs: typed frontend configuration values.
Outputs: historical import names resolving to typed frontend configuration values.
Lifecycle: Compatibility facade; it owns no independent configuration behavior.
"""

from .frontend.configuration import (
    _Configuration,
    _ParameterColumn,
    _ParameterDrive,
    _SuppressionColumn,
    _configuration_column,
    _configure_model,
)


__all__ = [
    "_Configuration",
    "_ParameterColumn",
    "_ParameterDrive",
    "_SuppressionColumn",
    "_configuration_column",
    "_configure_model",
]
