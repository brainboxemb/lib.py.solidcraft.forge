"""Normalize typed frontend feature history into semantic feature IR.

Inputs: Hole/plastic/pattern/shell frontend objects and normalized body history.
Outputs: backend-neutral feature, pattern and modifier semantic nodes.
Lifecycle: Active semantic normalizer.
"""
from __future__ import annotations

from math import isfinite

from ...core import Depth, Faces, _BoundOffset, _hole_spec, _pv as pv, parameters_in
from ...frontend.features import (
    BossFeatureShape,
    HoleFeatureShape,
    LipFeatureShape,
    RestFeatureShape,
    SnapFitFeatureShape,
)
from ...frontend.history import ExportedFeatureShape
from ...frontend.modifiers import ShellShape
from ...frontend.primitives import CylinderPrimitive
from ...frontend.placement import AnchoredFeatureShape, PlacedShape
from ...frontend.patterns import CircularPatternShape, RectangularPatternShape
from ...frontend.shape import Shape, _legacy_shape_kind
from ..base import BodyIR, BoundOffsetIR, CylinderIR, FeaturePlacementIR
from ..body import IRNode, LegacyShapeIR, ShellIR
from ..features import (
    BossFeatureIR,
    CircularPatternIR,
    HoleIR,
    LipFeatureIR,
    PlasticFeatureIR,
    PlasticFeatureSpecIR,
    RectangularPatternIR,
    RestFeatureIR,
    SnapFitFeatureIR,
)
from ..operations import AnchoredCylinderIR, AxisLineIR, FaceSetIR
from .body import _normalize_node
from .configuration import _pattern_authored_feature_ref, resolve_feature_ref

def _semantic_feature_offset(value):
    if isinstance(value, _BoundOffset):
        return BoundOffsetIR(
            axis=value.axis,
            reference=value.reference,
            delta=value.delta,
        )
    return value


def _anchored_feature_placement(
    tool_shape: Shape,
    target_shape: Shape,
) -> tuple[Shape, FeaturePlacementIR] | None:
    if isinstance(tool_shape, AnchoredFeatureShape):
        child = tool_shape.source
        authored_target = tool_shape.target
        parent_anchor = tool_shape.parent_anchor
        child_anchor = tool_shape.child_anchor
        offset = tool_shape.offset
    elif _legacy_shape_kind(tool_shape, "anchored"):
        child, authored_target, parent_anchor, child_anchor, offset = tool_shape.data
    else:
        return None
    if authored_target is not target_shape and authored_target != target_shape:
        return None
    try:
        placement = FeaturePlacementIR(
            mode="anchored",
            parent_anchor=parent_anchor.value,
            child_anchor=child_anchor.value,
            offset=tuple(
                _semantic_feature_offset(value)
                for value in offset
            ),
        )
    except (AttributeError, TypeError, ValueError):
        return None
    return child, placement


def _absolute_feature_placement(
    tool_shape: Shape,
) -> tuple[Shape, FeaturePlacementIR] | None:
    if isinstance(tool_shape, PlacedShape):
        feature = tool_shape.source
        x, y, z = tool_shape.point
    elif _legacy_shape_kind(tool_shape, "placed3d"):
        feature, x, y, z = tool_shape.data
    else:
        return None
    if not isinstance(feature, Shape):
        return None
    try:
        placement = FeaturePlacementIR(
            mode="absolute",
            point=(x, y, z),
        )
    except (TypeError, ValueError):
        return None
    return feature, placement


def _hole_ir_from_feature(
    target: BodyIR,
    feature: Shape,
    placement: FeaturePlacementIR,
) -> HoleIR | None:
    if not (
        isinstance(feature, HoleFeatureShape)
        or _legacy_shape_kind(feature, "hole")
    ):
        return None
    spec = _hole_spec(feature)
    direction = spec["direction"]
    if direction is not None:
        if (
            not isinstance(direction, (tuple, list))
            or len(direction) != 3
        ):
            return None
        if any(parameters_in(value) for value in direction):
            if isinstance(feature, HoleFeatureShape):
                raise ValueError(
                    "Hole direction currently requires one fixed XYZ vector; "
                    "Parameter/Expression direction components are unsupported"
                )
            return None
        try:
            semantic_direction = tuple(float(pv(value)) for value in direction)
        except (TypeError, ValueError):
            return None
        if (
            any(not isfinite(value) for value in semantic_direction)
            or all(value == 0 for value in semantic_direction)
        ):
            return None
    else:
        semantic_direction = None

    countersink_angle = spec["countersink_angle"]
    if countersink_angle is not None:
        try:
            angle_value = pv(countersink_angle)
        except (TypeError, ValueError):
            return None
        if not isfinite(angle_value) or not 0 < angle_value < 180:
            return None

    depth = spec["depth"]
    if depth is Depth.THROUGH_ALL:
        depth_mode = "through_all"
        semantic_depth = None
    else:
        depth_mode = "distance"
        semantic_depth = depth

    try:
        return HoleIR(
            target=target,
            placement=placement,
            hole_type=spec["type"],
            diameter=spec["diameter"],
            depth_mode=depth_mode,
            depth=semantic_depth,
            direction=semantic_direction,
            counterbore_diameter=spec["counterbore_diameter"],
            counterbore_depth=spec["counterbore_depth"],
            countersink_diameter=spec["countersink_diameter"],
            countersink_angle=countersink_angle,
            thread=spec["thread"],
            hand=spec["hand"],
            thread_depth=spec["thread_depth"],
            modeled=spec["modeled"],
            ease_out=spec["ease_out"],
        )
    except ValueError:
        return None


def _portable_anchored_cylinder(
    target: IRNode,
    target_shape: Shape,
    tool_shape: Shape,
    operation: str,
) -> AnchoredCylinderIR | None:
    """Normalize the qualified Cylinder.attach(...)+/- target CSG slice."""
    if not isinstance(target, BodyIR) or operation not in {"join", "cut"}:
        return None
    anchored = _anchored_feature_placement(tool_shape, target_shape)
    if anchored is None:
        return None
    child, placement = anchored
    if isinstance(child, CylinderPrimitive):
        cylinder = CylinderIR(
            height=child.height,
            diameter=child.diameter,
            axis=child.axis.value,
        )
    elif _legacy_shape_kind(child, "cylinder"):
        height, diameter, axis, _anchor = child.data
        cylinder = CylinderIR(
            height=height,
            diameter=diameter,
            axis=axis,
        )
    else:
        return None
    if cylinder.axis != "Z":
        return None
    try:
        return AnchoredCylinderIR(
            target=target,
            cylinder=cylinder,
            placement=placement,
            operation=operation,
        )
    except ValueError:
        return None


def _portable_hole(
    target: IRNode,
    target_shape: Shape,
    tool_shape: Shape,
) -> HoleIR | None:
    """Normalize absolute or stable anchored Hole-family feature placement."""
    if not isinstance(target, BodyIR):
        return None

    while (
        isinstance(tool_shape, ExportedFeatureShape)
        or _legacy_shape_kind(tool_shape, "exported_feature")
    ):
        if isinstance(tool_shape, ExportedFeatureShape):
            tool_shape = tool_shape.source
        else:
            tool_shape, _name = tool_shape.data

    absolute = _absolute_feature_placement(tool_shape)
    if absolute is not None:
        feature, placement = absolute
        return _hole_ir_from_feature(target, feature, placement)

    anchored = _anchored_feature_placement(tool_shape, target_shape)
    if anchored is None:
        return None
    feature, placement = anchored
    if not (
        isinstance(feature, HoleFeatureShape)
        or _legacy_shape_kind(feature, "hole")
    ):
        return None

    # Placement semantics are backend-neutral. Backend support for a
    # particular anchor/variant is checked during lowering, not by forcing
    # valid authored Hole intent back through LegacyShapeIR.
    return _hole_ir_from_feature(target, feature, placement)


def _fixed_vector_from_shape(value):
    if value is None:
        return None
    if (
        not isinstance(value, (tuple, list))
        or len(value) != 3
        or any(parameters_in(component) for component in value)
    ):
        return None
    try:
        vector = tuple(float(pv(component)) for component in value)
    except (TypeError, ValueError):
        return None
    if (
        any(not isfinite(component) for component in vector)
        or all(component == 0 for component in vector)
    ):
        return None
    return vector


def _plastic_feature_spec_ir(feature: Shape) -> PlasticFeatureSpecIR | None:
    try:
        if isinstance(feature, LipFeatureShape):
            return LipFeatureIR(width=feature.width, height=feature.height)
        if _legacy_shape_kind(feature, "lip"):
            width, height = feature.data
            return LipFeatureIR(width=width, height=height)

        if isinstance(feature, SnapFitFeatureShape):
            length = feature.length
            thickness = feature.thickness
            width = feature.width
            catch_depth = feature.catch_depth
            catch_length = feature.catch_length
            hook = feature.hook
            direction = feature.direction
        elif _legacy_shape_kind(feature, "snap_fit"):
            (
                length,
                thickness,
                width,
                catch_depth,
                catch_length,
                hook,
                direction,
            ) = feature.data
        else:
            length = None
        if length is not None:
            hook_ir = _fixed_vector_from_shape(hook)
            direction_ir = _fixed_vector_from_shape(direction)
            if hook_ir is None or (
                direction is not None and direction_ir is None
            ):
                return None
            return SnapFitFeatureIR(
                length=length,
                thickness=thickness,
                width=width,
                catch_depth=catch_depth,
                catch_length=catch_length,
                hook=hook_ir,
                direction=direction_ir,
            )

        if isinstance(feature, BossFeatureShape):
            diameter = feature.diameter
            height = feature.height
            hole_diameter = feature.hole_diameter
            direction = feature.direction
        elif _legacy_shape_kind(feature, "boss"):
            diameter, height, hole_diameter, direction = feature.data
        else:
            diameter = None
        if diameter is not None:
            direction_ir = _fixed_vector_from_shape(direction)
            if direction is not None and direction_ir is None:
                return None
            return BossFeatureIR(
                diameter=diameter,
                height=height,
                hole_diameter=hole_diameter,
                direction=direction_ir,
            )

        if isinstance(feature, RestFeatureShape):
            width = feature.width
            height = feature.height
            length = feature.length
            along = feature.along
            direction = feature.direction
        elif _legacy_shape_kind(feature, "rest"):
            width, height, length, along, direction = feature.data
        else:
            return None
        along_ir = _fixed_vector_from_shape(along)
        direction_ir = _fixed_vector_from_shape(direction)
        if (
            (along is not None and along_ir is None)
            or (direction is not None and direction_ir is None)
        ):
            return None
        return RestFeatureIR(
            width=width,
            height=height,
            length=length,
            along=along_ir,
            direction=direction_ir,
        )
    except (TypeError, ValueError):
        return None


def _portable_plastic_feature(
    target: IRNode,
    target_shape: Shape,
    tool_shape: Shape,
) -> PlasticFeatureIR | None:
    if not isinstance(target, BodyIR):
        return None

    while (
        isinstance(tool_shape, ExportedFeatureShape)
        or _legacy_shape_kind(tool_shape, "exported_feature")
    ):
        if isinstance(tool_shape, ExportedFeatureShape):
            tool_shape = tool_shape.source
        else:
            tool_shape, _name = tool_shape.data

    placed = _absolute_feature_placement(tool_shape)
    if placed is None:
        placed = _anchored_feature_placement(tool_shape, target_shape)
    if placed is None:
        return None

    feature, placement = placed
    spec = _plastic_feature_spec_ir(feature)
    if spec is None:
        return None
    try:
        return PlasticFeatureIR(
            target=target,
            placement=placement,
            feature=spec,
        )
    except ValueError:
        return None


def _pattern_axis_ir(axis_spec) -> AxisLineIR | None:
    if isinstance(axis_spec, str):
        try:
            return AxisLineIR(direction=axis_spec)
        except ValueError:
            return None
    if (
        not isinstance(axis_spec, (tuple, list))
        or len(axis_spec) != 2
    ):
        return None
    origin, direction = axis_spec
    if (
        not isinstance(origin, (tuple, list))
        or len(origin) != 3
        or not isinstance(direction, (tuple, list))
        or len(direction) != 3
        or any(parameters_in(value) for value in direction)
    ):
        return None
    try:
        return AxisLineIR(
            direction=tuple(float(pv(value)) for value in direction),
            origin=tuple(origin),
        )
    except (TypeError, ValueError):
        return None


def _portable_pattern(shape: Shape) -> BodyIR | None:
    if isinstance(shape, RectangularPatternShape):
        original = shape.source
        sources = shape.features
        direction1 = shape.direction1
        count1 = shape.count1
        spacing1 = shape.spacing1
        direction2 = shape.direction2
        count2 = shape.count2
        spacing2 = shape.spacing2
        alignment1 = shape.alignment1
        alignment2 = shape.alignment2
        reversed1 = shape.reversed1
        reversed2 = shape.reversed2
        pattern_kind = "rectangular"
    elif _legacy_shape_kind(shape, "rectangular_pattern"):
        (
            original,
            sources,
            direction1,
            count1,
            spacing1,
            direction2,
            count2,
            spacing2,
            alignment1,
            alignment2,
            reversed1,
            reversed2,
        ) = shape.data
        pattern_kind = "rectangular"
    elif isinstance(shape, CircularPatternShape):
        original = shape.source
        sources = shape.features
        axis_spec = shape.axis
        count = shape.count
        angle = shape.angle
        alignment = shape.alignment
        reversed = shape.reversed
        pattern_kind = "circular"
    elif _legacy_shape_kind(shape, "circular_pattern"):
        (
            original,
            sources,
            axis_spec,
            count,
            angle,
            alignment,
            reversed,
        ) = shape.data
        pattern_kind = "circular"
    else:
        return None

    base = _normalize_node(original)
    if not isinstance(base, BodyIR):
        return None

    try:
        refs = tuple(
            _pattern_authored_feature_ref(original, base, source)
            for source in sources
        )
        if any(ref is None for ref in refs):
            return None

        if pattern_kind == "rectangular":
            node = RectangularPatternIR(
                base=base,
                sources=refs,
                direction1=tuple(float(value) for value in direction1),
                count1=count1,
                spacing1=spacing1,
                direction2=(
                    tuple(float(value) for value in direction2)
                    if direction2 is not None
                    else None
                ),
                count2=count2,
                spacing2=spacing2,
                alignment1=alignment1,
                alignment2=alignment2,
                reversed1=reversed1,
                reversed2=reversed2,
            )
        else:
            axis = _pattern_axis_ir(axis_spec)
            if axis is None:
                return None
            node = CircularPatternIR(
                base=base,
                sources=refs,
                axis=axis,
                count=count,
                angle=angle,
                alignment=alignment,
                reversed=reversed,
            )
        for ref in refs:
            resolve_feature_ref(base, ref)
        return node
    except (TypeError, ValueError):
        return None


def _portable_shell(shape: Shape) -> ShellIR | None:
    """Normalize shell intent over any already typed body history."""
    if isinstance(shape, ShellShape):
        base_shape = shape.source
        thickness = shape.thickness
        faces = shape.open_faces
    elif _legacy_shape_kind(shape, "shell") and len(shape.data) == 3:
        base_shape, thickness, faces = shape.data
    else:
        return None
    base = _normalize_node(base_shape)
    if not isinstance(base, BodyIR):
        return None

    try:
        semantic_faces = FaceSetIR(
            tuple(Faces(face).value for face in faces)
        )
        return ShellIR(
            base=base,
            thickness=thickness,
            open_faces=semantic_faces,
        )
    except (TypeError, ValueError):
        return None
