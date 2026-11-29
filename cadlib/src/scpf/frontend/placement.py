"""Own typed placement and attachment authoring objects.

Inputs: typed shapes, coordinates, anchors and placement intent.
Outputs: immutable translation, absolute-placement and anchored-feature frontend values.
Lifecycle: Active frontend owner.
"""

from math import isfinite

from .scalars import _dim_add, _dim_sub, _pv
from .selectors import Anchor, Faces, _BoundOffset
from .shape import Shape, TypedShape, _legacy_shape_kind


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


def _shape_center(shape):
    """Return one nominal CENTER using typed frontend state first."""
    if not isinstance(shape, Shape):
        raise TypeError("align() target must be a Shape")

    primitive_center = shape._alignment_center()
    if primitive_center is not None:
        return primitive_center

    from .operations import BooleanShape
    from .primitives import CylinderPrimitive

    if isinstance(shape, TranslationShape):
        center = _shape_center(shape.source)
        return tuple(
            _dim_add(center[index], shape.offset[index])
            for index in range(3)
        )
    if _legacy_shape_kind(shape, "translated"):
        child, delta = shape.data
        center = _shape_center(child)
        return tuple(_dim_add(center[index], delta[index]) for index in range(3))

    if isinstance(shape, PlacedShape):
        child = shape.source
        if not isinstance(child, CylinderPrimitive):
            raise ValueError(
                "CENTER alignment only supports placed Cylinder CSG shapes"
            )
        center = _shape_center(child)
        return tuple(
            _dim_add(shape.point[index], center[index])
            for index in range(3)
        )
    if _legacy_shape_kind(shape, "placed3d"):
        child, x, y, z = shape.data
        if not _legacy_shape_kind(child, "cylinder"):
            raise ValueError(
                "CENTER alignment only supports placed Cylinder CSG shapes"
            )
        center = _shape_center(child)
        base = (x, y, z)
        return tuple(_dim_add(base[index], center[index]) for index in range(3))

    if isinstance(shape, BooleanShape) and shape.operation in {"join", "intersect"}:
        left_center = _shape_center(shape.target)
        right_center = _shape_center(shape.tool)
    elif _legacy_shape_kind(shape, "union", "intersection"):
        left, right = shape.data
        left_center = _shape_center(left)
        right_center = _shape_center(right)
    else:
        left_center = right_center = None

    if left_center is not None:
        if left_center != right_center:
            raise ValueError(
                "CENTER alignment of a CSG composite requires operands "
                "with the same center"
            )
        return left_center

    raise ValueError(
        "CENTER alignment currently supports direct Box, Sphere, Cylinder, Cone "
        "and centered CSG composites"
    )


def _move_shape(shape, x=0, y=0, z=0):
    offsets = (x, y, z)
    if not all(isfinite(_pv(value)) for value in offsets):
        raise ValueError("move() requires finite coordinates")

    from .modifiers import FilletShape, ShellShape
    from .patterns import CircularPatternShape, RectangularPatternShape

    unsupported = (
        FilletShape,
        ShellShape,
        RectangularPatternShape,
        CircularPatternShape,
    )
    if isinstance(shape, unsupported) or _legacy_shape_kind(
        shape,
        "fillet",
        "shell",
        "rectangular_pattern",
        "circular_pattern",
    ):
        raise ValueError("move() currently supports only primitive and CSG shapes")
    return TranslationShape(shape, offsets)


def _at_shape(shape, x=0, y=0, z=0, *, anchor=Anchor.CENTER, child=Anchor.CENTER):
    if isinstance(x, Shape):
        if y != 0 or z != 0:
            raise ValueError(
                "at(target, ...) does not accept coordinate y/z arguments"
            )
        try:
            anchor = Anchor(anchor)
            child = Anchor(child)
        except ValueError as exc:
            raise ValueError("at() requires valid Anchor values") from exc
        if anchor is not Anchor.CENTER or child is not Anchor.CENTER:
            raise ValueError(
                "shape-to-shape at() currently supports CENTER-to-CENTER only"
            )
        target_center = _shape_center(x)
        child_center = _shape_center(shape)
        delta = tuple(
            _dim_sub(target_center[index], child_center[index])
            for index in range(3)
        )
        return TranslationShape(shape, delta)

    if child is not Anchor.CENTER:
        raise ValueError("child= is only valid for shape-to-shape at()")
    placed = shape._place_at_coordinates(x, y, z, anchor)
    if placed is not None:
        return placed

    if anchor is not Anchor.CENTER or child is not Anchor.CENTER:
        raise ValueError(
            "anchor/child are only valid for geometric primitives or "
            "shape-to-shape at()"
        )

    from .features import (
        BossFeatureShape,
        HoleFeatureShape,
        LipFeatureShape,
        RestFeatureShape,
        SnapFitFeatureShape,
    )
    from .profiles import CircleProfileShape, PolygonProfileShape, RectangleProfileShape

    positioned_types = (
        CircleProfileShape,
        PolygonProfileShape,
        RectangleProfileShape,
        PositionedShape,
    )
    placed_types = (
        HoleFeatureShape,
        LipFeatureShape,
        SnapFitFeatureShape,
        BossFeatureShape,
        RestFeatureShape,
    )
    if isinstance(shape, positioned_types):
        return PositionedShape(shape, (x, y, z))
    if isinstance(shape, placed_types):
        return PlacedShape(shape, (x, y, z))

    if type(shape) is Shape:
        if _legacy_shape_kind(shape, "circle", "rectangle", "polygon", "positioned"):
            return PositionedShape(shape, (x, y, z))
        if _legacy_shape_kind(
            shape,
            "cylinder",
            "hole",
            "lip",
            "snap_fit",
            "boss",
            "rest",
        ):
            return PlacedShape(shape, (x, y, z))

    raise ValueError("at() does not support this shape")


def _anchor_to_shape(shape, target, parent_anchor, child_anchor, offset):
    from .features import (
        BossFeatureShape,
        HoleFeatureShape,
        LipFeatureShape,
        RestFeatureShape,
        SnapFitFeatureShape,
    )
    from .primitives import CylinderPrimitive

    supported = (
        CylinderPrimitive,
        HoleFeatureShape,
        LipFeatureShape,
        SnapFitFeatureShape,
        BossFeatureShape,
        RestFeatureShape,
    )
    if not isinstance(shape, supported) and not _legacy_shape_kind(
        shape,
        "cylinder",
        "linear_repeat",
        "hole",
        "lip",
        "snap_fit",
        "boss",
        "rest",
    ):
        raise ValueError(
            "attach() supports Cylinder, Hole, plastic features and their supported patterns"
        )
    if not isinstance(target, Shape):
        raise TypeError("anchor target must be an existing Shape")
    try:
        parent_anchor = Anchor(parent_anchor)
        child_anchor = Anchor(child_anchor)
    except ValueError as exc:
        raise ValueError("unknown parent or child anchor") from exc
    if not isinstance(offset, (tuple, list)) or len(offset) != 2:
        raise ValueError("offset must be a pair (x, y)")
    for index, value in enumerate(offset):
        if isinstance(value, _BoundOffset):
            expected_axis = "X" if index == 0 else "Y"
            if value.axis != expected_axis:
                raise ValueError(
                    f"offset position {index} requires {expected_axis} bounds"
                )
            if not isfinite(_pv(value.delta)):
                raise ValueError("bound offset must be finite")
        else:
            _pv(value)
    return AnchoredFeatureShape(
        shape,
        target,
        parent_anchor,
        child_anchor,
        tuple(offset),
    )


def _on_shape(shape, target, *, face=Faces.TOP, offset=(0, 0)):
    try:
        face = Faces(face)
    except ValueError as exc:
        raise ValueError("on() face must be a Faces value") from exc
    face_to_anchor = {
        Faces.TOP: Anchor.TOP,
        Faces.BOTTOM: Anchor.BOTTOM,
        Faces.LEFT: Anchor.LEFT,
        Faces.RIGHT: Anchor.RIGHT,
        Faces.FRONT: Anchor.FRONT,
        Faces.BACK: Anchor.BACK,
    }
    return _anchor_to_shape(
        shape,
        target,
        face_to_anchor[face],
        Anchor.BOTTOM,
        offset,
    )


def _attach_shape(
    shape,
    target,
    *,
    parent=Anchor.TOP,
    child=Anchor.BOTTOM,
    offset=(0, 0),
):
    return _anchor_to_shape(shape, target, parent, child, offset)


__all__ = [
    "TranslationShape",
    "PlacedShape",
    "PlacedBoxShape",
    "PositionedShape",
    "AnchoredFeatureShape",
]
