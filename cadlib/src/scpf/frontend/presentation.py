"""Typed frontend presentation/material authoring objects."""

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


__all__ = ["MaterialAssignmentShape", "AppearanceAssignmentShape"]
