"""Normalize typed primitive placement into semantic placement IR.

Inputs: typed primitive objects, anchors and placement coordinates.
Outputs: backend-neutral primitive/PlacementIR values preserving symbolic dimensions.
Lifecycle: Active semantic normalizer.
"""
from __future__ import annotations

from functools import singledispatch

from ...frontend.placement import (
    PlacedBoxShape,
    PlacedShape,
    TranslationShape,
)
from ...frontend.scalars import _dim_add
from ...frontend.shape import Shape
from ...frontend.primitives import (
    Primitive,
    BoxPrimitive,
    SpherePrimitive,
    TorusPrimitive,
    CylinderPrimitive,
    ConePrimitive,
)
from ..base import BoxIR, ConeIR, CylinderIR, PlacementIR, SphereIR, TorusIR
from ..body import IRNode


def _anchor_vector(anchor) -> tuple[int, int, int]:
    return tuple(int(value) for value in anchor.vector)


def _shift_point(point, delta):
    return tuple(
        _dim_add(current, added)
        for current, added in zip(point, delta)
    )


@singledispatch
def _primitive_ir(primitive):
    return None


@_primitive_ir.register(BoxPrimitive)
def _box_ir(primitive):
    return BoxIR(
        length=primitive.length,
        width=primitive.width,
        height=primitive.thickness,
    )


@_primitive_ir.register(SpherePrimitive)
def _sphere_ir(primitive):
    return SphereIR(radius=primitive.radius)


@_primitive_ir.register(TorusPrimitive)
def _torus_ir(primitive):
    return TorusIR(
        major_radius=primitive.major_radius,
        minor_radius=primitive.minor_radius,
    )


@_primitive_ir.register(CylinderPrimitive)
def _cylinder_ir(primitive):
    return CylinderIR(
        height=primitive.height,
        diameter=primitive.diameter,
        axis=primitive.axis.value,
    )


@_primitive_ir.register(ConePrimitive)
def _cone_ir(primitive):
    return ConeIR(
        height=primitive.height,
        diameter=primitive.diameter,
        top_diameter=primitive.top_diameter,
        axis=primitive.axis.value,
    )


def _typed_placement(primitive, point, anchor, *, explicit=False, source_kind="placement"):
    geometry = _primitive_ir(primitive)
    if geometry is None:
        return None
    return PlacementIR(
        primitive=geometry,
        point=point,
        anchor=_anchor_vector(anchor),
        explicit=explicit,
        source_kind=source_kind,
    )


def _portable_placement(shape: Shape) -> PlacementIR | None:
    """Normalize typed primitive/placement authoring into semantic IR."""
    if isinstance(shape, Primitive):
        return _typed_placement(
            shape,
            (0, 0, 0),
            shape.anchor,
        )

    if isinstance(shape, PlacedBoxShape):
        box = shape.source
        x, y, z = shape.point
        anchor = shape.anchor
    else:
        box = None

    if box is not None:
        if not isinstance(box, BoxPrimitive):
            return None
        return _typed_placement(
            box,
            (x, y, z),
            anchor,
            explicit=True,
        )

    if isinstance(shape, PlacedShape):
        child = shape.source
        x, y, z = shape.point
    else:
        child = None

    if child is not None:
        if not isinstance(child, (CylinderPrimitive, ConePrimitive)):
            return None
        return _typed_placement(
            child,
            (x, y, z),
            child.anchor,
            explicit=True,
        )

    if isinstance(shape, TranslationShape):
        child, delta = shape.source, shape.offset
    else:
        child = None

    if child is not None:
        placement = _portable_placement(child)
        if placement is None:
            return None
        return PlacementIR(
            primitive=placement.primitive,
            point=_shift_point(placement.point, delta),
            anchor=placement.anchor,
            explicit=True,
            source_kind="translated",
        )

    return None


def _portable_csg_placement(node: IRNode) -> bool:
    """Accept the already-qualified primitive PlacementIR forms inside CSG."""
    return (
        isinstance(node, PlacementIR)
        and isinstance(
            node.primitive,
            (BoxIR, CylinderIR, ConeIR, SphereIR, TorusIR),
        )
    )


_PLANE_NORMAL_INDEX = {"XY": 2, "XZ": 1, "YZ": 0}
_PLANE_AXES = {
    "XY": {"X", "Y"},
    "XZ": {"X", "Z"},
    "YZ": {"Y", "Z"},
}
