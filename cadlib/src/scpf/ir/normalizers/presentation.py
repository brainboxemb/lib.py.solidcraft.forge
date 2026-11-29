"""Normalize frontend presentation assignments into semantic IR.

Inputs: material, appearance and display assignment frontend history.
Outputs: backend-neutral presentation semantic nodes.
Lifecycle: Active semantic normalizer.
"""
from __future__ import annotations

from ...frontend.presentation import (
    AppearanceAssignmentShape,
    MaterialAssignmentShape,
)
from ...frontend.shape import Shape, _legacy_shape_kind
from ..base import BodyIR
from ..presentation import AppearanceAssignmentIR, MaterialAssignmentIR


def _portable_presentation(shape: Shape, normalize_node) -> BodyIR | None:
    if isinstance(shape, MaterialAssignmentShape):
        base_shape = shape.source
        name = shape.name
        density = shape.density_g_cm3
        color = shape.color
        kind = "material"
    elif _legacy_shape_kind(shape, "material_assignment"):
        base_shape, name, density, color = shape.data
        kind = "material"
    elif isinstance(shape, AppearanceAssignmentShape):
        base_shape = shape.source
        color = shape.color
        kind = "appearance"
    elif _legacy_shape_kind(shape, "appearance_assignment"):
        base_shape, color = shape.data
        kind = "appearance"
    else:
        return None

    base = normalize_node(base_shape)
    if not isinstance(base, BodyIR):
        return None

    try:
        if kind == "material":
            return MaterialAssignmentIR(
                base=base,
                name=name,
                density_g_cm3=density,
                color=color,
            )
        return AppearanceAssignmentIR(base=base, color=color)
    except ValueError:
        return None
