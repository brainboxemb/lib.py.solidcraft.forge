"""Own typed body-composition and rigid-operation authoring objects.

Inputs: typed shapes, Boolean operands, transforms and taper intent.
Outputs: immutable frontend body-operation history for semantic normalization.
Lifecycle: Active frontend owner.
"""

from math import isfinite

from .scalars import _pv
from .selectors import Axis
from .shape import TypedShape, _legacy_shape_kind, _shape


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


def _csg_operand(shape, other, operator):
    """Validate one public Boolean operand without backend knowledge."""
    other = _shape(other)
    from .presentation import AppearanceAssignmentShape, MaterialAssignmentShape

    assigned = (AppearanceAssignmentShape, MaterialAssignmentShape)
    if (
        isinstance(shape, assigned)
        or isinstance(other, assigned)
        or _legacy_shape_kind(shape, "material_assignment", "appearance_assignment")
        or _legacy_shape_kind(other, "material_assignment", "appearance_assignment")
    ):
        raise TypeError(
            f"material/appearance-assigned Shapes cannot be combined with {operator}. "
            "Finish one physical part's Shape geometry before calling "
            "with_material() or with_appearance(). For separate physical "
            "parts, use component occurrences in an Assembly."
        )
    return other


def _boolean_shape(shape, other, operation, operator):
    return BooleanShape(operation, shape, _csg_operand(shape, other, operator))


def _transform_shape(
    shape,
    *,
    translate=(0, 0, 0),
    axis=Axis.Z,
    angle=0,
    origin=(0, 0, 0),
):
    """Validate and create one authored rigid-body transform."""

    def point3(value, label):
        if not isinstance(value, (tuple, list)) or len(value) != 3:
            raise ValueError(f"{label} must be an XYZ tuple")
        result = tuple(value)
        if any(
            isinstance(item, bool) or not isfinite(_pv(item))
            for item in result
        ):
            raise ValueError(f"{label} must contain finite CAD dimensions")
        return result

    translation = point3(translate, "transform translate")
    rotation_origin = point3(origin, "transform origin")
    try:
        principal = axis if isinstance(axis, Axis) else Axis(axis)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "transform axis must be Axis.X, Axis.Y or Axis.Z"
        ) from exc
    if isinstance(angle, bool) or not isfinite(_pv(angle)):
        raise ValueError("transform angle must be finite")
    if all(_pv(value) == 0 for value in translation) and _pv(angle) == 0:
        raise ValueError(
            "transform requires a non-zero translation or rotation"
        )
    axis_vector = {
        Axis.X: (1.0, 0.0, 0.0),
        Axis.Y: (0.0, 1.0, 0.0),
        Axis.Z: (0.0, 0.0, 1.0),
    }[principal]
    return SolidTransformShape(
        shape,
        translation,
        axis_vector,
        angle,
        rotation_origin,
    )


def _taper_box(shape, *, from_z, inset):
    """Validate and create one tapered Box history object."""
    from .primitives import BoxPrimitive

    if isinstance(shape, BoxPrimitive):
        width = shape.length
        height = shape.width
        depth = shape.thickness
    elif _legacy_shape_kind(shape, "box"):
        width, height, depth, _anchor = shape.data
    else:
        raise ValueError("taper() currently requires a Box")

    if not 0 < _pv(from_z) < _pv(depth):
        raise ValueError("taper from_z must lie within the box depth")
    if not 0 < _pv(inset) * 2 < min(_pv(width), _pv(height)):
        raise ValueError("taper inset must be below half the footprint")
    return TaperedBoxShape(shape, from_z, inset)


__all__ = [
    "BooleanShape",
    "SolidTransformShape",
    "TaperedBoxShape",
]
