"""Own frontend material and appearance assignment objects.

Inputs: typed shapes plus material, appearance, color and display intent.
Outputs: immutable presentation-assignment history for semantic normalization.
Lifecycle: Active frontend owner.
"""

from .shape import TypedShape


class MaterialAssignmentShape(TypedShape):
    def __init__(self, source, name, density_g_cm3, color):
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "density_g_cm3", density_g_cm3)
        object.__setattr__(self, "color", color)
        super().__init__(
            "material_assignment",
            (source, name, density_g_cm3, color),
        )


class AppearanceAssignmentShape(TypedShape):
    def __init__(self, source, color):
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "color", color)
        super().__init__("appearance_assignment", (source, color))


def _material_shape(shape, name, *, density_g_cm3, color=None):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("material name must be a non-empty string")
    if (
        not isinstance(density_g_cm3, (int, float))
        or not 0 < density_g_cm3 <= 1000
    ):
        raise ValueError("material density must be in (0, 1000] g/cm3")
    if color is not None and (
        not isinstance(color, str)
        or len(color) != 7
        or color[0] != "#"
        or any(c not in "0123456789abcdefABCDEF" for c in color[1:])
    ):
        raise ValueError("material color must be a #RRGGBB hex string")
    return MaterialAssignmentShape(shape, name, density_g_cm3, color)


def _appearance_shape(shape, color):
    if (
        not isinstance(color, str)
        or len(color) != 7
        or color[0] != "#"
        or any(c not in "0123456789abcdefABCDEF" for c in color[1:])
    ):
        raise ValueError("appearance color must be a #RRGGBB hex string")
    return AppearanceAssignmentShape(shape, color.upper())


__all__ = ["MaterialAssignmentShape", "AppearanceAssignmentShape"]
