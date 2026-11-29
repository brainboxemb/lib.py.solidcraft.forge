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
)
from ...frontend.scalars import Parameter, parameters_in
from ...frontend.selectors import Depth
from ...frontend.shape import Shape, TypedShape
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
    "kind",
    "data",
    "_configuration",
    "_feature_name",
    "_feature_suppressed",
})


def _typed_values(value: TypedShape):
    """Yield named semantic state, never the legacy kind/data snapshot."""
    return tuple(
        item
        for name, item in vars(value).items()
        if name not in _TYPED_METADATA
    )


def _typed_parameter_values(value: TypedShape):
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
    return _typed_values(value)


def _collect_parameters(value, found=None):
    """Collect named symbolic parameters in deterministic first-use order."""
    if found is None:
        found = {}

    if isinstance(value, SketchLengthDimension):
        _collect_parameters(value.value, found)
        return found

    if isinstance(value, TypedShape):
        _collect_parameters(_typed_parameter_values(value), found)
        return found
    if type(value) is Shape:
        _collect_parameters(value.data, found)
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

    if isinstance(value, TypedShape):
        _count_parameter_names(_typed_values(value), found)
        return found

    if type(value) is Shape:
        if value.kind == "rectangular_pattern":
            (
                original,
                _sources,
                _dir1,
                count1,
                _spacing1,
                _dir2,
                count2,
                _spacing2,
                _alignment1,
                _alignment2,
                _reversed1,
                _reversed2,
            ) = value.data
            found.update(
                parameter.name
                for parameter in parameters_in(count1, count2)
            )
            _count_parameter_names(original, found)
            return found
        if value.kind == "sketch_pattern_rectangular":
            (
                source,
                count,
                _spacing,
                _direction,
                count2,
                _spacing2,
                _direction2,
                _alignment,
                _alignment2,
                _reversed,
                _reversed2,
            ) = value.data
            found.update(
                parameter.name
                for parameter in parameters_in(count, count2)
            )
            _count_parameter_names(source, found)
            return found
        if value.kind == "circular_pattern":
            (
                original,
                _sources,
                _axis,
                count,
                _angle,
                _alignment,
                _reversed,
            ) = value.data
            found.update(
                parameter.name for parameter in parameters_in(count)
            )
            _count_parameter_names(original, found)
            return found
        _count_parameter_names(value.data, found)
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

    if isinstance(value, TypedShape):
        _angle_parameter_names(_typed_values(value), found)
        return found

    if type(value) is Shape:
        if value.kind == "hole":
            angle = _hole_spec(value)["countersink_angle"]
            if angle is not None:
                found.update(
                    parameter.name for parameter in parameters_in(angle)
                )
            return found
        if value.kind == "sheet_fold":
            original, _line, angle, _fixed, _position, _flip = value.data
            found.update(parameter.name for parameter in parameters_in(angle))
            _angle_parameter_names(original, found)
            return found
        if value.kind == "sheet_edge_flange":
            original, _edges, _height, angle, _height_from, _position, _flip = value.data
            found.update(parameter.name for parameter in parameters_in(angle))
            _angle_parameter_names(original, found)
            return found
        if value.kind == "circular_pattern":
            (
                original,
                _sources,
                _axis,
                _count,
                angle,
                _alignment,
                _reversed,
            ) = value.data
            if angle is not None:
                found.update(
                    parameter.name for parameter in parameters_in(angle)
                )
            _angle_parameter_names(original, found)
            return found
        if value.kind == "sketch_base_revolve":
            (
                _sketch_name,
                _plane,
                _origin,
                _plane_offset,
                _profiles,
                angle,
                _axis,
                _direction,
                _operations,
                _rotation,
            ) = value.data
            found.update(parameter.name for parameter in parameters_in(angle))
        _angle_parameter_names(value.data, found)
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

    if isinstance(value, TypedShape):
        _length_parameter_names(_typed_values(value), found)
        return found

    if type(value) is Shape:
        if value.kind == "hole":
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
            direction = spec["direction"]
            if direction is not None:
                _length_parameter_names(direction, found)
            return found
        if value.kind == "sheet_base":
            (
                _sketch_name, _plane, origin, plane_offset, profiles, operations,
                thickness, bend_radius, _k_factor, _rule_name,
            ) = value.data
            _length_parameter_names(
                (origin, plane_offset, profiles, operations, thickness, bend_radius),
                found,
            )
            return found
        if value.kind == "sheet_contour_flange":
            contour, distance, thickness, bend_radius, _k_factor, _rule_name, _flip, _reverse = value.data
            _length_parameter_names(
                (contour, distance, thickness, bend_radius),
                found,
            )
            return found
        if value.kind == "sheet_fold":
            original, line, _angle, fixed, _position, _flip = value.data
            _length_parameter_names((original, line, fixed), found)
            return found
        if value.kind == "sheet_edge_flange":
            original, _edges, height, _angle, _height_from, _position, _flip = value.data
            _length_parameter_names((original, height), found)
            return found
        if value.kind == "sheet_hem":
            original, _edges, length, gap, _flip = value.data
            _length_parameter_names((original, length, gap), found)
            return found
        if value.kind == "sheet_path_flange":
            original, _edge, path, radius = value.data
            _length_parameter_names((original, path, radius), found)
            return found
        if value.kind == "sheet_perforate":
            original, diameter, pitch, margin, _pattern = value.data
            _length_parameter_names((original, diameter, pitch, margin), found)
            return found
        if value.kind == "rectangular_pattern":
            (
                original,
                _sources,
                _dir1,
                _count1,
                spacing1,
                _dir2,
                _count2,
                spacing2,
                _alignment1,
                _alignment2,
                _reversed1,
                _reversed2,
            ) = value.data
            _length_parameter_names(original, found)
            _length_parameter_names(spacing1, found)
            if spacing2 is not None:
                _length_parameter_names(spacing2, found)
            return found
        if value.kind == "sketch_pattern_rectangular":
            (
                source,
                _count,
                spacing,
                _direction,
                _count2,
                spacing2,
                _direction2,
                _alignment,
                _alignment2,
                _reversed,
                _reversed2,
            ) = value.data
            _length_parameter_names(source, found)
            _length_parameter_names(spacing, found)
            if spacing2 is not None:
                _length_parameter_names(spacing2, found)
            return found
        if value.kind == "circular_pattern":
            (
                original,
                _sources,
                axis,
                _count,
                _angle,
                _alignment,
                _reversed,
            ) = value.data
            _length_parameter_names(original, found)
            if not isinstance(axis, str):
                origin, _direction = axis
                _length_parameter_names(origin, found)
            return found
        if value.kind == "sketch_base_revolve":
            for index, item in enumerate(value.data):
                if index != 5:
                    _length_parameter_names(item, found)
            return found
        _length_parameter_names(value.data, found)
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

    if isinstance(value, TypedShape):
        _ratio_parameter_names(_typed_values(value), found)
        return found

    if type(value) is Shape:
        if value.kind == "sheet_base":
            _sketch_name, _plane, _origin, _offset, _profiles, _operations, _thickness, _radius, k_factor, _rule = value.data
            found.update(parameter.name for parameter in parameters_in(k_factor))
            return found
        if value.kind == "sheet_contour_flange":
            contour, _distance, _thickness, _radius, k_factor, _rule, _flip, _reverse = value.data
            found.update(parameter.name for parameter in parameters_in(k_factor))
            _ratio_parameter_names(contour, found)
            return found
        _ratio_parameter_names(value.data, found)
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
