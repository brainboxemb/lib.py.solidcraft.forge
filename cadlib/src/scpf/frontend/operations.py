"""Typed frontend body-composition and placement objects."""

from .shape import Shape, TypedShape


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


class TranslationShape(TypedShape):
    """Translate one authored Shape by an XYZ offset."""

    def __init__(self, source, offset):
        offset = tuple(offset)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "offset", offset)
        super().__init__("translated", (source, offset))


class PlacedShape(TypedShape):
    """Absolute XYZ placement wrapper for a feature or primitive."""

    def __init__(self, source, point):
        point = tuple(point)
        if len(point) != 3:
            raise ValueError("PlacedShape point must contain XYZ coordinates")
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "point", point)
        super().__init__("placed3d", (source, *point))


class PlacedBoxShape(TypedShape):
    """Absolute Box placement retaining the authored anchor selector."""

    def __init__(self, source, point, anchor):
        point = tuple(point)
        if len(point) != 3:
            raise ValueError("PlacedBoxShape point must contain XYZ coordinates")
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "point", point)
        object.__setattr__(self, "anchor", anchor)
        super().__init__("placed_box", (source, *point, anchor))


class PositionedShape(TypedShape):
    """Compatibility placement for planar/profile authoring values."""

    def __init__(self, source, point):
        point = tuple(point)
        if len(point) != 3:
            raise ValueError("PositionedShape point must contain XYZ coordinates")
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "point", point)
        super().__init__("positioned", (source, *point))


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


__all__ = [
    "BooleanShape",
    "TranslationShape",
    "PlacedShape",
    "PlacedBoxShape",
    "PositionedShape",
    "SolidTransformShape",
    "TaperedBoxShape",
]
