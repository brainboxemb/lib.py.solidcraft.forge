"""Own compiler validation errors and shared numeric guards.

Inputs: invalid or boundary-sensitive compiler/normalization values.
Outputs: stable ModelError failures and small validation helpers.
Lifecycle: Active shared compiler-boundary support owner.
"""
from math import isfinite

from ..frontend.scalars import _pv as pv


class ModelError(ValueError):
    """Report unsupported or invalid CAD model intent."""


def require_positive(value, label):
    num = pv(value)
    if not isfinite(num) or num <= 0:
        raise ModelError(f"{label} must be positive")
    return num


# Private compatibility name used by backend lowering.
_require_positive = require_positive
