"""Own semantic display and material body-history IR.

Inputs: normalized presentation assignments and semantic body history.
Outputs: immutable backend-neutral material/display semantic nodes.
Lifecycle: Active semantic-IR owner.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from .base import BodyIR


def _color(value: str | None, *, required: bool) -> str | None:
    if value is None and not required:
        return None
    if (
        not isinstance(value, str)
        or len(value) != 7
        or value[0] != "#"
        or any(char not in "0123456789ABCDEFabcdef" for char in value[1:])
    ):
        raise ValueError("presentation color must be #RRGGBB")
    return value.upper()


@dataclass(frozen=True)
class MaterialAssignmentIR(BodyIR):
    """Assign one reviewed material definition to a typed body history."""

    base: BodyIR
    name: str
    density_g_cm3: float
    color: str | None = None
    source_kind: str = "material_assignment"

    def __post_init__(self):
        if not isinstance(self.base, BodyIR):
            raise ValueError("MaterialAssignmentIR base must be BodyIR")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("MaterialAssignmentIR name must be non-empty")
        if (
            isinstance(self.density_g_cm3, bool)
            or not isinstance(self.density_g_cm3, (int, float))
            or not isfinite(self.density_g_cm3)
            or not 0 < self.density_g_cm3 <= 1000
        ):
            raise ValueError(
                "MaterialAssignmentIR density must be in (0, 1000] g/cm3"
            )
        object.__setattr__(
            self,
            "color",
            _color(self.color, required=False),
        )


@dataclass(frozen=True)
class AppearanceAssignmentIR(BodyIR):
    """Assign display-only RGB appearance to a typed body history."""

    base: BodyIR
    color: str
    source_kind: str = "appearance_assignment"

    def __post_init__(self):
        if not isinstance(self.base, BodyIR):
            raise ValueError("AppearanceAssignmentIR base must be BodyIR")
        object.__setattr__(
            self,
            "color",
            _color(self.color, required=True),
        )
