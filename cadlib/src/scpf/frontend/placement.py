"""Typed frontend placement and attachment authoring objects."""

from .shape import TypedShape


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


class AnchoredFeatureShape(TypedShape):
    """Place one feature relative to an existing authored Shape."""

    def __init__(self, source, target, parent_anchor, child_anchor, offset):
        offset = tuple(offset)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "target", target)
        object.__setattr__(self, "parent_anchor", parent_anchor)
        object.__setattr__(self, "child_anchor", child_anchor)
        object.__setattr__(self, "offset", offset)
        super().__init__(
            "anchored",
            (source, target, parent_anchor, child_anchor, offset),
        )


__all__ = [
    "TranslationShape",
    "PlacedShape",
    "PlacedBoxShape",
    "PositionedShape",
    "AnchoredFeatureShape",
]
