"""Normalize symbolic parameters and scalar values for semantic IR.

Inputs: frontend Parameters, Expressions and plain scalar values.
Outputs: backend-neutral semantic scalar values with dependencies preserved.
Lifecycle: Active semantic normalizer.
"""
from __future__ import annotations

from ...frontend.features import HoleFeatureShape, _hole_spec
from ...frontend.patterns import CircularPatternShape, RectangularPatternShape
from ...frontend.operations import SolidTransformShape
from ...frontend.primitives import (
    BoxPrimitive,
    ConePrimitive,
    CylinderPrimitive,
    SpherePrimitive,
    TorusPrimitive,
)
from ...frontend.scalars import Parameter, parameters_in
from ...frontend.selectors import Depth
from ...frontend.shape import Shape
from ...frontend.sheet_metal import (
    SheetBaseShape,
    SheetContourFlangeShape,
    SheetEdgeFlangeShape,
    SheetFoldShape,
    SheetHemShape,
    SheetPathFlangeShape,
    SheetPerforateShape,
)
from ...frontend.sketch import (
    SketchLengthDimension,
    SketchRectangularPatternShape,
    SketchRevolveShape,
)
from ..base import ParameterIR


_TYPED_METADATA = frozenset({
    "_configuration",
    "_feature_name",
    "_feature_suppressed",
})


def _typed_values(value: Shape):
    """Yield named semantic state from one immutable authoring Shape."""
    return tuple(
        item
        for name, item in vars(value).items()
        if name not in _TYPED_METADATA
    )


def _typed_parameter_values(value: Shape):
    """Return semantic parameter-discovery order for typed authoring objects.

    Attribute insertion order is an implementation detail and must not change
    the stable first-use ordering exposed by existing compiler documents.
    """
    if isinstance(value, BoxPrimitive):
        return (value.length, value.width, value.thickness, value.anchor)
    if isinstance(value, CylinderPrimitive):
        return (value.height, value.diameter, value.axis, value.anchor)
    if isinstance(value, ConePrimitive):
        return (
            value.height,
            value.diameter,
            value.top_diameter,
            value.axis,
            value.anchor,
        )
    if isinstance(value, SpherePrimitive):
        return (value.radius, value.anchor)
    if isinstance(value, TorusPrimitive):
        return (value.major_radius, value.minor_radius, value.anchor)
    return _typed_values(value)


def _collect_parameters(value, found=None):
    """Collect named symbolic parameters in deterministic first-use order."""
    if found is None:
        found = {}

    if isinstance(value, SketchLengthDimension):
        _collect_parameters(value.value, found)
        return found

    if isinstance(value, Shape):
        _collect_parameters(_typed_parameter_values(value), found)
        return found
    if isinstance(value, dict):
        for item in value.values():
            _collect_parameters(item, found)
        return found

    if isinstance(value, (tuple, list)):
        for item in value:
            _collect_parameters(item, found)
        return found

    for parameter in parameters_in(value):
        previous = found.setdefault(parameter.name, parameter.value)
        if previous != parameter.value:
            raise ValueError(
                f"conflicting values for parameter {parameter.name}"
            )
    return found


def _count_parameter_names(value, found=None):
    """Collect direct Parameters used as unitless native feature counts."""
    if found is None:
        found = set()

    if isinstance(value, RectangularPatternShape):
        found.update(
            parameter.name
            for parameter in parameters_in(value.count1, value.count2)
        )
        _count_parameter_names(value.source, found)
        return found
    if isinstance(value, SketchRectangularPatternShape):
        found.update(
            parameter.name
            for parameter in parameters_in(value.count, value.count2)
        )
        _count_parameter_names(value.source, found)
        return found
    if isinstance(value, CircularPatternShape):
        found.update(
            parameter.name for parameter in parameters_in(value.count)
        )
        _count_parameter_names(value.source, found)
        return found

    if isinstance(value, Shape):
        _count_parameter_names(_typed_values(value), found)
        return found

    if isinstance(value, dict):
        for item in value.values():
            _count_parameter_names(item, found)
        return found
    if isinstance(value, (tuple, list)):
        for item in value:
            _count_parameter_names(item, found)
    return found


def _angle_parameter_names(value, found=None):
    """Collect parameters whose qualified semantic role is an angle."""
    if found is None:
        found = set()

    if isinstance(value, HoleFeatureShape):
        angle = value.countersink_angle
        if angle is not None:
            found.update(
                parameter.name for parameter in parameters_in(angle)
            )
        return found
    if isinstance(value, SheetFoldShape):
        found.update(parameter.name for parameter in parameters_in(value.angle))
        _angle_parameter_names(value.source, found)
        return found
    if isinstance(value, SheetEdgeFlangeShape):
        found.update(parameter.name for parameter in parameters_in(value.angle))
        _angle_parameter_names(value.source, found)
        return found
    if isinstance(value, CircularPatternShape):
        if value.angle is not None:
            found.update(
                parameter.name for parameter in parameters_in(value.angle)
            )
        _angle_parameter_names(value.source, found)
        return found
    if isinstance(value, SketchRevolveShape):
        found.update(parameter.name for parameter in parameters_in(value.angle))
        _angle_parameter_names(
            (
                value.profiles,
                value.operations,
            ),
            found,
        )
        return found

    if isinstance(value, SolidTransformShape):
        found.update(parameter.name for parameter in parameters_in(value.angle))
        _angle_parameter_names(value.source, found)
        return found

    if isinstance(value, Shape):
        _angle_parameter_names(_typed_values(value), found)
        return found

    if isinstance(value, dict):
        for item in value.values():
            _angle_parameter_names(item, found)
        return found
    if isinstance(value, (tuple, list)):
        for item in value:
            _angle_parameter_names(item, found)
    return found


def _length_parameter_names(value, found=None):
    """Collect parameters used in the currently-qualified length-valued slots."""
    if found is None:
        found = set()

    if isinstance(value, SketchLengthDimension):
        _length_parameter_names(value.value, found)
        return found

    if isinstance(value, HoleFeatureShape):
        spec = _hole_spec(value)
        for field in (
            "diameter",
            "depth",
            "counterbore_diameter",
            "counterbore_depth",
            "countersink_diameter",
            "thread_depth",
        ):
            candidate = spec[field]
            if candidate is not None and candidate is not Depth.THROUGH_ALL:
                _length_parameter_names(candidate, found)
        ease_out = spec["ease_out"]
        if ease_out is not None and not isinstance(ease_out, str):
            _length_parameter_names(ease_out, found)
        if spec["direction"] is not None:
            _length_parameter_names(spec["direction"], found)
        return found

    if isinstance(value, SheetBaseShape):
        _length_parameter_names(
            (
                value.origin,
                value.plane_offset,
                value.profiles,
                value.operations,
                value.thickness,
                value.bend_radius,
            ),
            found,
        )
        return found
    if isinstance(value, SheetContourFlangeShape):
        _length_parameter_names(
            (
                value.contour,
                value.distance,
                value.thickness,
                value.bend_radius,
            ),
            found,
        )
        return found
    if isinstance(value, SheetFoldShape):
        _length_parameter_names(
            (value.source, value.line, value.fixed),
            found,
        )
        return found
    if isinstance(value, SheetEdgeFlangeShape):
        _length_parameter_names(
            (value.source, value.height),
            found,
        )
        return found
    if isinstance(value, SheetHemShape):
        _length_parameter_names(
            (value.source, value.length, value.gap),
            found,
        )
        return found
    if isinstance(value, SheetPathFlangeShape):
        _length_parameter_names(
            (value.source, value.path, value.radius),
            found,
        )
        return found
    if isinstance(value, SheetPerforateShape):
        _length_parameter_names(
            (value.source, value.diameter, value.pitch, value.margin),
            found,
        )
        return found
    if isinstance(value, RectangularPatternShape):
        _length_parameter_names(value.source, found)
        _length_parameter_names(value.spacing1, found)
        if value.spacing2 is not None:
            _length_parameter_names(value.spacing2, found)
        return found
    if isinstance(value, SketchRectangularPatternShape):
        _length_parameter_names(value.source, found)
        _length_parameter_names(value.spacing, found)
        if value.spacing2 is not None:
            _length_parameter_names(value.spacing2, found)
        return found
    if isinstance(value, CircularPatternShape):
        _length_parameter_names(value.source, found)
        if not isinstance(value.axis, str):
            origin, _direction = value.axis
            _length_parameter_names(origin, found)
        return found
    if isinstance(value, SketchRevolveShape):
        _length_parameter_names(
            (
                value.sketch_name,
                value.plane,
                value.origin,
                value.offset,
                value.profiles,
                value.axis,
                value.direction,
                value.operations,
                value.rotation,
                value.dimensions,
            ),
            found,
        )
        return found

    if isinstance(value, SolidTransformShape):
        _length_parameter_names(
            (value.source, value.translation, value.origin),
            found,
        )
        return found

    if isinstance(value, Shape):
        _length_parameter_names(_typed_values(value), found)
        return found

    if isinstance(value, dict):
        for item in value.values():
            _length_parameter_names(item, found)
        return found
    if isinstance(value, (tuple, list)):
        for item in value:
            _length_parameter_names(item, found)
        return found

    found.update(parameter.name for parameter in parameters_in(value))
    return found


def _ratio_parameter_names(value, found=None):
    """Collect dimensionless continuous sheet-rule parameters."""
    if found is None:
        found = set()

    if isinstance(value, SheetBaseShape):
        found.update(
            parameter.name for parameter in parameters_in(value.k_factor)
        )
        return found
    if isinstance(value, SheetContourFlangeShape):
        found.update(
            parameter.name for parameter in parameters_in(value.k_factor)
        )
        _ratio_parameter_names(value.contour, found)
        return found

    if isinstance(value, Shape):
        _ratio_parameter_names(_typed_values(value), found)
        return found

    if isinstance(value, (tuple, list)):
        for item in value:
            _ratio_parameter_names(item, found)
    return found


def _parameter_ir(shape: Shape) -> tuple[ParameterIR, ...]:
    values = _collect_parameters(shape)
    length_parameters = _length_parameter_names(shape)
    angle_parameters = _angle_parameter_names(shape)
    count_parameters = _count_parameter_names(shape)
    ratio_parameters = _ratio_parameter_names(shape)
    return tuple(
        ParameterIR(
            name,
            value,
            roles=tuple(
                role
                for role, names in (
                    ("length", length_parameters),
                    ("angle", angle_parameters),
                    ("count", count_parameters),
                    ("ratio", ratio_parameters),
                )
                if name in names
            ),
        )
        for name, value in values.items()
    )
