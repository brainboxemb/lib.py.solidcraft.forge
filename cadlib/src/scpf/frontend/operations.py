"""Typed frontend body-composition authoring objects."""

from .shape import TypedShape


class BooleanShape(TypedShape):
    """One authored Boolean relationship between two Shapes."""

    def __init__(self, operation, target, tool):
        if operation not in {"join", "cut", "intersect"}:
            raise ValueError("BooleanShape operation must be join, cut or intersect")
        object.__setattr__(self, "operation", operation)
        object.__setattr__(self, "target", target)
        object.__setattr__(self, "tool", tool)
        kind = {
            "join": "union",
            "cut": "difference",
            "intersect": "intersection",
        }[operation]
        super().__init__(kind, (target, tool))


class SolidTransformShape(TypedShape):
    """One authored rigid-body transform history feature."""

    def __init__(self, source, translation, axis, angle, origin):
        translation = tuple(translation)
        axis = tuple(axis)
        origin = tuple(origin)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "translation", translation)
        object.__setattr__(self, "axis", axis)
        object.__setattr__(self, "angle", angle)
        object.__setattr__(self, "origin", origin)
        super().__init__(
            "solid_transform",
            (source, translation, axis, angle, origin),
        )


class TaperedBoxShape(TypedShape):
    """Taper one authored Box from a Z section toward its top face."""

    def __init__(self, source, from_z, inset):
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "from_z", from_z)
        object.__setattr__(self, "inset", inset)
        super().__init__("tapered_box", (source, from_z, inset))


__all__ = ["BooleanShape", "SolidTransformShape", "TaperedBoxShape"]
