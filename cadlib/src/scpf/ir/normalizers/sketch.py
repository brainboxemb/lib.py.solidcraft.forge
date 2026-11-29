"""Normalize typed Sketch authoring into semantic sketch and operation IR.

Inputs: sketch frames, entities, relations, chains and sketch-derived frontend results.
Outputs: backend-neutral SketchIR and related extrude/revolve semantic nodes.
Lifecycle: Active semantic normalizer.
"""
from __future__ import annotations

from math import isfinite

from ...frontend.profiles import PolygonProfileShape, TextProfileShape
from ...frontend.scalars import _dim_add, _pv as pv, parameters_in
from ...frontend.selectors import Anchor, Depth
from ...frontend.shape import Shape, _legacy_shape_kind
from ...frontend.sketch import (
    AttachedSketchExtrusionShape,
    ConnectedProfileShape,
    OpenSketchChainShape,
    Sketch,
    SketchLengthDimension,
    SketchMirrorShape,
    SketchMovePointsShape,
    SketchOrientationConstraint,
    SketchRectangularPatternShape,
    StandaloneSketchExtrusionShape,
)
from ..base import BodyIR
from ..body import IRNode
from ..operations import ExtrudeIR
from ..profiles import (
    CircleProfileIR,
    PolygonProfileIR,
    ProfileIR,
    RectangleProfileIR,
    RoundedRectangleProfileIR,
    SlotProfileIR,
)
from ..sketch import (
    PlaneIR,
    SketchChainIR,
    SketchChainSegmentIR,
    SketchCoordinateDimensionIR,
    SketchEntityGraphIR,
    SketchEntityRefIR,
    SketchGraphEntityIR,
    SketchIR,
    SketchLengthDimensionIR,
    SketchLineIR,
    SketchMirrorIR,
    SketchMovePointsIR,
    SketchOrientationConstraintIR,
    SketchPointIR,
    SketchRectangularPatternIR,
    SketchRelationsIR,
    SketchSupportIR,
    TextEntityIR,
)
from .profiles import _extrude_regions, _profile_ir_from_shape

_PLANE_NORMAL_INDEX = {"XY": 2, "XZ": 1, "YZ": 0}
_PLANE_AXES = {
    "XY": {"X", "Y"},
    "XZ": {"X", "Z"},
    "YZ": {"Y", "Z"},
}


def normalize_sketch_entities(sketch) -> SketchEntityGraphIR:
    """Normalize public Sketch contents independently from support/consumers."""
    if not isinstance(sketch, Sketch):
        raise TypeError("Sketch entity normalization requires a Sketch")
    if not sketch._closed or sketch._token is not None:
        raise ValueError(
            "Sketch entity normalization requires a completed Sketch scope"
        )

    entities = []
    references = {}
    for index, (profile, profile_anchor, offset) in enumerate(
        sketch._profiles
    ):
        semantic = _sketch_graph_profile_ir(
            sketch,
            profile,
            profile_anchor,
            offset,
        )
        if semantic is None:
            raise ValueError(
                f"Sketch entity {profile.kind!r} is outside semantic graph IR"
            )
        entities.append(semantic)
        references[id(profile)] = SketchEntityRefIR("entity", index)

    open_chains = []
    for chain in sketch._chains:
        semantic = _sketch_chain_ir(chain, closed=False)
        if semantic is None:
            raise ValueError(
                "Sketch open chain is outside semantic SketchChainIR"
            )
        open_chains.append(semantic)

    operations = []
    for index, operation in enumerate(sketch._operations):
        if isinstance(operation, SketchRectangularPatternShape):
            source = operation.source
            operation_kind = "rectangular_pattern"
        elif isinstance(operation, SketchMirrorShape):
            source = operation.source
            operation_kind = "mirror"
        elif _legacy_shape_kind(operation, "sketch_pattern_rectangular"):
            source = operation.data[0]
            operation_kind = "rectangular_pattern"
        elif _legacy_shape_kind(operation, "sketch_mirror"):
            source = operation.data[0]
            operation_kind = "mirror"
        else:
            raise ValueError(
                f"unsupported Sketch operation {operation.kind!r}"
            )

        source_ref = references.get(id(source))
        if source_ref is None:
            raise ValueError(
                "Sketch operation source has no semantic graph identity"
            )

        if operation_kind == "rectangular_pattern":
            if isinstance(operation, SketchRectangularPatternShape):
                count = operation.count
                spacing = operation.spacing
                direction = operation.direction
                count2 = operation.count2
                spacing2 = operation.spacing2
                direction2 = operation.direction2
                alignment = operation.alignment
                alignment2 = operation.alignment2
                reversed1 = operation.reversed
                reversed2 = operation.reversed2
            else:
                (
                    _source,
                    count,
                    spacing,
                    direction,
                    count2,
                    spacing2,
                    direction2,
                    alignment,
                    alignment2,
                    reversed1,
                    reversed2,
                ) = operation.data
            semantic = SketchRectangularPatternIR(
                source=source_ref,
                count=count,
                spacing=spacing,
                direction=tuple(direction),
                count2=count2,
                spacing2=spacing2,
                direction2=(
                    tuple(direction2)
                    if direction2 is not None
                    else None
                ),
                alignment=alignment,
                alignment2=alignment2,
                reversed=reversed1,
                reversed2=reversed2,
            )
        else:
            axis = (
                operation.axis
                if isinstance(operation, SketchMirrorShape)
                else operation.data[1]
            )
            semantic = SketchMirrorIR(
                source=source_ref,
                axis=axis,
            )

        operations.append(semantic)
        references[id(operation)] = SketchEntityRefIR(
            "operation",
            index,
        )

    return SketchEntityGraphIR(
        entities=tuple(entities),
        open_chains=tuple(open_chains),
        operations=tuple(operations),
    )


def _plane_ir(orientation: str, offset=None) -> PlaneIR | None:
    """Normalize one principal standalone Sketch plane without native ids."""
    if orientation not in _PLANE_NORMAL_INDEX:
        return None
    distance = 0 if offset is None else offset
    origin = [0, 0, 0]
    origin[_PLANE_NORMAL_INDEX[orientation]] = distance
    try:
        return PlaneIR(orientation=orientation, origin=tuple(origin))
    except ValueError:
        return None


def _semantic_dimension_key(value):
    """Identity key for authored CAD dimensions without evaluating symbols."""
    parameters = parameters_in(value)
    if not parameters:
        return ("number", float(pv(value)))
    expression = getattr(value, "expression", None)
    if not isinstance(expression, str) or not expression:
        return None
    return (
        "expression",
        expression,
        tuple(parameter.name for parameter in parameters),
    )


def _same_semantic_dimension(left, right) -> bool:
    """Compare authored dimension intent, using values only when non-symbolic."""
    if left is right:
        return True
    left_key = _semantic_dimension_key(left)
    right_key = _semantic_dimension_key(right)
    if left_key is None or right_key is None:
        return False
    if left_key[0] == right_key[0] == "number":
        return abs(left_key[1] - right_key[1]) <= 1e-12
    return left_key == right_key


def _parameterized_rectangle_relations(
    profile: PolygonProfileIR,
) -> SketchRelationsIR | None:
    """Normalize the bounded #440 rectangle relation graph before lowering."""
    if (
        not isinstance(profile, PolygonProfileIR)
        or len(profile.points) != 4
        or not any(
            parameters_in(value)
            for point in profile.points
            for value in point
        )
    ):
        return None

    p1, p2, p3, p4 = profile.points
    values = tuple(
        tuple(float(pv(value)) for value in point)
        for point in profile.points
    )
    if any(not isfinite(value) for point in values for value in point):
        return None

    # This first slice is deliberately the already-qualified origin-based
    # axis-aligned rectangle from native-revolve. Compare symbolic equality
    # without baking current values into semantic identity.
    if any(parameters_in(value) for value in (p1[0], p1[1], p2[0], p4[1])):
        return None
    if (
        abs(values[0][0]) > 1e-12
        or abs(values[0][1]) > 1e-12
        or abs(values[1][0]) > 1e-12
        or abs(values[3][1]) > 1e-12
        or not _same_semantic_dimension(p2[1], p3[1])
        or not _same_semantic_dimension(p3[0], p4[0])
        or values[1][1] <= 0
        or values[2][0] <= 0
    ):
        return None

    return SketchRelationsIR(
        points=tuple(
            SketchPointIR(position=tuple(point))
            for point in profile.points
        ),
        lines=(
            SketchLineIR(0, 1),
            SketchLineIR(1, 2),
            SketchLineIR(2, 3),
            SketchLineIR(3, 0),
        ),
        constraints=(
            SketchOrientationConstraintIR(0, "vertical"),
            SketchOrientationConstraintIR(1, "horizontal"),
            SketchOrientationConstraintIR(2, "vertical"),
            SketchOrientationConstraintIR(3, "horizontal"),
        ),
        dimensions=(
            SketchLengthDimensionIR(0, p2[1]),
            SketchLengthDimensionIR(1, p3[0]),
        ),
    )


def _parameterized_polygon_coordinate_relations(
    profile: PolygonProfileIR,
) -> SketchRelationsIR | None:
    """Normalize generic parameterized Polygon point coordinates into Sketch IR."""
    if (
        not isinstance(profile, PolygonProfileIR)
        or not any(
            parameters_in(value)
            for point in profile.points
            for value in point
        )
    ):
        return None

    values = tuple(
        tuple(float(pv(value)) for value in point)
        for point in profile.points
    )
    if any(not isfinite(value) for point in values for value in point):
        return None

    point_count = len(profile.points)
    return SketchRelationsIR(
        points=tuple(
            SketchPointIR(position=tuple(point))
            for point in profile.points
        ),
        lines=tuple(
            SketchLineIR(index, (index + 1) % point_count)
            for index in range(point_count)
        ),
        coordinate_dimensions=tuple(
            SketchCoordinateDimensionIR(
                point=index,
                axis=axis,
                value=point[coordinate],
            )
            for index, point in enumerate(profile.points)
            for coordinate, axis in enumerate(("x", "y"))
        ),
    )

def _sketch_graph_from_payload(
    sketch_name,
    plane,
    profiles,
    operations,
) -> SketchEntityGraphIR | None:
    """Normalize stored Sketch entities/operations without requiring Sketch object state."""
    class _PayloadSketch:
        pass

    sketch = _PayloadSketch()
    sketch.name = sketch_name
    sketch.plane = plane

    entities = []
    references = {}
    for index, (profile, profile_anchor, offset) in enumerate(profiles):
        semantic = _sketch_graph_profile_ir(
            sketch,
            profile,
            profile_anchor,
            offset,
        )
        if semantic is None:
            return None
        entities.append(semantic)
        references[id(profile)] = SketchEntityRefIR("entity", index)

    semantic_operations = []
    for index, operation in enumerate(operations):
        if isinstance(operation, SketchRectangularPatternShape):
            source = operation.source
            operation_kind = "rectangular_pattern"
        elif isinstance(operation, SketchMovePointsShape):
            if len(profiles) != 1 or len(operations) != 1:
                return None
            source = profiles[0][0]
            if not isinstance(source, ConnectedProfileShape):
                return None
            operation_kind = "move_points"
        elif isinstance(operation, SketchMirrorShape):
            source = operation.source
            operation_kind = "mirror"
        elif _legacy_shape_kind(operation, "sketch_pattern_rectangular"):
            source = operation.data[0]
            operation_kind = "rectangular_pattern"
        elif _legacy_shape_kind(operation, "sketch_move_points"):
            if len(profiles) != 1 or len(operations) != 1:
                return None
            source = profiles[0][0]
            if not _legacy_shape_kind(source, "connected_profile"):
                return None
            operation_kind = "move_points"
        elif _legacy_shape_kind(operation, "sketch_mirror"):
            source = operation.data[0]
            operation_kind = "mirror"
        else:
            return None

        source_ref = references.get(id(source))
        if source_ref is None:
            return None
        try:
            if operation_kind == "rectangular_pattern":
                if isinstance(operation, SketchRectangularPatternShape):
                    count = operation.count
                    spacing = operation.spacing
                    direction = operation.direction
                    count2 = operation.count2
                    spacing2 = operation.spacing2
                    direction2 = operation.direction2
                    alignment = operation.alignment
                    alignment2 = operation.alignment2
                    reversed1 = operation.reversed
                    reversed2 = operation.reversed2
                else:
                    (
                        _source,
                        count,
                        spacing,
                        direction,
                        count2,
                        spacing2,
                        direction2,
                        alignment,
                        alignment2,
                        reversed1,
                        reversed2,
                    ) = operation.data
                semantic = SketchRectangularPatternIR(
                    source=source_ref,
                    count=count,
                    spacing=spacing,
                    direction=tuple(direction),
                    count2=count2,
                    spacing2=spacing2,
                    direction2=(
                        tuple(direction2)
                        if direction2 is not None
                        else None
                    ),
                    alignment=alignment,
                    alignment2=alignment2,
                    reversed=reversed1,
                    reversed2=reversed2,
                )
            elif operation_kind == "move_points":
                moves = (
                    operation.moves
                    if isinstance(operation, SketchMovePointsShape)
                    else operation.data[0]
                )
                semantic = SketchMovePointsIR(
                    source=source_ref,
                    moves=tuple(
                        (tuple(source), tuple(target))
                        for source, target in moves
                    ),
                )
            else:
                axis = (
                    operation.axis
                    if isinstance(operation, SketchMirrorShape)
                    else operation.data[1]
                )
                semantic = SketchMirrorIR(
                    source=source_ref,
                    axis=axis,
                )
        except (TypeError, ValueError):
            return None
        semantic_operations.append(semantic)
        references[id(operation)] = SketchEntityRefIR(
            "operation",
            index,
        )

    try:
        return SketchEntityGraphIR(
            entities=tuple(entities),
            operations=tuple(semantic_operations),
        )
    except ValueError:
        return None


def _explicit_polygon_relations(
    profiles,
    semantic_profiles,
    constraints,
    dimensions,
) -> SketchRelationsIR | None:
    """Normalize explicit public Sketch segment relations without backend ids."""
    if not constraints and not dimensions:
        return None
    if len(profiles) != 1 or len(semantic_profiles) != 1:
        return None

    profile, profile_anchor, _offset = profiles[0]
    if (
        not isinstance(profile, PolygonProfileShape)
        or profile_anchor is not None
        or not isinstance(semantic_profiles[0], PolygonProfileIR)
    ):
        return None

    polygon = semantic_profiles[0]
    line_count = len(polygon.points)
    semantic_constraints = []
    semantic_dimensions = []

    for constraint in constraints:
        if (
            not isinstance(constraint, SketchOrientationConstraint)
            or constraint.segment.profile is not profile
            or constraint.segment.sketch is None
            or not 0 <= constraint.segment.index < line_count
        ):
            return None
        semantic_constraints.append(
            SketchOrientationConstraintIR(
                constraint.segment.index,
                constraint.orientation,
            )
        )

    for dimension in dimensions:
        if (
            not isinstance(dimension, SketchLengthDimension)
            or dimension.segment.profile is not profile
            or dimension.segment.sketch is None
            or not 0 <= dimension.segment.index < line_count
        ):
            return None
        semantic_dimensions.append(
            SketchLengthDimensionIR(
                dimension.segment.index,
                dimension.value,
            )
        )

    try:
        return SketchRelationsIR(
            points=tuple(
                SketchPointIR(position=tuple(point))
                for point in polygon.points
            ),
            lines=tuple(
                SketchLineIR(index, (index + 1) % line_count)
                for index in range(line_count)
            ),
            constraints=tuple(semantic_constraints),
            dimensions=tuple(semantic_dimensions),
            authored=True,
        )
    except ValueError:
        return None


def _sketch_ir_from_payload(
    sketch_name,
    plane,
    origin,
    plane_offset,
    profiles,
    operations,
    rotation,
    *,
    support: SketchSupportIR | None = None,
    constraints=(),
    dimensions=(),
) -> SketchIR | None:
    if plane not in ("XY", "XZ", "YZ"):
        return None
    if origin is not None and plane_offset is not None:
        return None
    if origin is not None:
        try:
            plane_ir = PlaneIR(
                orientation=plane,
                origin=tuple(origin),
            )
        except (TypeError, ValueError):
            return None
    else:
        plane_ir = _plane_ir(plane, plane_offset)
    if plane_ir is None:
        return None

    graph = _sketch_graph_from_payload(
        sketch_name,
        plane,
        profiles,
        operations,
    )
    if graph is None:
        return None

    semantic_profiles = tuple(
        entity
        for entity in graph.entities
        if isinstance(
            entity,
            (
                CircleProfileIR,
                RectangleProfileIR,
                RoundedRectangleProfileIR,
                SlotProfileIR,
                PolygonProfileIR,
            ),
        )
    )
    relations = _explicit_polygon_relations(
        profiles,
        semantic_profiles,
        constraints,
        dimensions,
    )
    if (constraints or dimensions) and relations is None:
        return None
    if (
        relations is None
        and len(semantic_profiles) == 1
        and isinstance(semantic_profiles[0], PolygonProfileIR)
    ):
        polygon = semantic_profiles[0]
        relations = (
            _parameterized_rectangle_relations(polygon)
            or _parameterized_polygon_coordinate_relations(polygon)
        )

    try:
        return SketchIR(
            name=sketch_name,
            plane=plane_ir,
            profiles=semantic_profiles,
            relations=relations,
            support=support,
            rotation=(
                None
                if rotation is None
                else tuple(float(value) for value in rotation)
            ),
            graph=graph,
        )
    except (TypeError, ValueError):
        return None

def _portable_standalone_sketch(shape: Shape) -> SketchIR | None:
    """Normalize one standalone open Sketch chain as semantic SketchIR."""
    if not (
        isinstance(shape, OpenSketchChainShape)
        or _legacy_shape_kind(shape, "sketch_open_chain")
    ):
        return None

    chain = _sketch_chain_ir(shape, closed=False)
    if chain is None or chain.plane is None:
        return None
    try:
        return SketchIR(
            name=chain.name,
            plane=chain.plane,
            profiles=(),
            graph=SketchEntityGraphIR(
                entities=(),
                open_chains=(chain,),
            ),
        )
    except ValueError:
        return None



def _portable_extrude(shape: Shape) -> ExtrudeIR | None:
    """Normalize standalone Sketch + Extrude semantics."""
    if isinstance(shape, StandaloneSketchExtrusionShape):
        sketch_name = shape.sketch_name
        plane = shape.plane
        origin = shape.origin
        plane_offset = shape.offset
        profiles = shape.profiles
        distance = shape.distance
        direction = shape.direction
        operations = shape.operations
        profile_picks = shape.profile_picks
        exact_regions = shape.exact_regions
        rotation = shape.rotation
        constraints = shape.constraints
        dimensions = shape.dimensions
    elif _legacy_shape_kind(shape, "sketch_base_extrusion"):
        (
            sketch_name,
            plane,
            origin,
            plane_offset,
            profiles,
            distance,
            direction,
            operations,
            profile_picks,
            exact_regions,
            rotation,
        ) = shape.data
        constraints = ()
        dimensions = ()
    else:
        return None

    sketch = _sketch_ir_from_payload(
        sketch_name,
        plane,
        origin,
        plane_offset,
        profiles,
        operations,
        rotation,
        constraints=constraints,
        dimensions=dimensions,
    )
    if sketch is None or direction not in {
        "positive", "negative", "symmetric"
    }:
        return None
    regions = _extrude_regions(
        sketch,
        profile_picks,
        exact_regions,
    )
    if regions is None:
        return None
    if distance is Depth.THROUGH_ALL:
        return None

    try:
        return ExtrudeIR(
            sketch=sketch,
            regions=regions,
            distance=distance,
            direction=direction,
        )
    except ValueError:
        return None


def _portable_attached_extrude(
    target: IRNode,
    target_shape: Shape,
    tool_shape: Shape,
    operation: str,
) -> ExtrudeIR | None:
    """Normalize Sketch(on=...) extrusion over one already-typed target."""
    if not isinstance(target, BodyIR) or operation not in {"join", "cut"}:
        return None
    if not (
        isinstance(tool_shape, AttachedSketchExtrusionShape)
        or _legacy_shape_kind(tool_shape, "explicit_sketch_extrusion")
    ):
        return None

    if isinstance(tool_shape, AttachedSketchExtrusionShape):
        sketch_name = tool_shape.sketch_name
        authored_target = tool_shape.target
        parent_anchor = tool_shape.parent
        plane_info = tool_shape.plane_info
        profiles = tool_shape.profiles
        distance = tool_shape.distance
        direction = tool_shape.direction
        operations = tool_shape.operations
        profile_picks = tool_shape.profile_picks
        exact_regions = tool_shape.exact_regions
        constraints = tool_shape.constraints
        dimensions = tool_shape.dimensions
    else:
        (
            sketch_name,
            authored_target,
            parent_anchor,
            plane_info,
            profiles,
            distance,
            direction,
            operations,
            profile_picks,
            exact_regions,
        ) = tool_shape.data
        constraints = ()
        dimensions = ()
    if authored_target is not target_shape:
        return None
    if any(isinstance(operation, SketchMovePointsShape) for operation in operations):
        raise ValueError(
            "Sketch.move_points() is currently qualified only for standalone Extrude"
        )
    plane_name, sketch_origin, sketch_rotation = plane_info

    # A default supported Sketch uses the public anchor surface. An explicit
    # plane remains a world frame while target still owns the body operation.
    if plane_name is None:
        try:
            parent = Anchor(parent_anchor).value
        except (TypeError, ValueError):
            return None
        plane_name = "XY"
        support = SketchSupportIR(
            target=target,
            parent=parent,
        )
        semantic_origin = None
    else:
        support = SketchSupportIR(
            target=target,
            parent=None,
        )
        semantic_origin = sketch_origin

    sketch = _sketch_ir_from_payload(
        sketch_name,
        plane_name,
        semantic_origin,
        None,
        profiles,
        operations,
        sketch_rotation,
        support=support,
        constraints=constraints,
        dimensions=dimensions,
    )
    if sketch is None or direction not in {
        "positive", "negative", "symmetric"
    }:
        return None
    regions = _extrude_regions(
        sketch,
        profile_picks,
        exact_regions,
    )
    if regions is None:
        return None

    through_all = distance is Depth.THROUGH_ALL
    if through_all and operation != "cut":
        return None

    try:
        return ExtrudeIR(
            sketch=sketch,
            regions=regions,
            distance=None if through_all else distance,
            direction=direction,
            operation=operation,
            target=target,
            through_all=through_all,
            source_kind="explicit_sketch_extrusion",
        )
    except ValueError:
        return None

def _sketch_chain_ir(
    shape: Shape,
    *,
    closed: bool | None = None,
    name: str | None = None,
    plane: str | None = None,
    offset=(0, 0),
) -> SketchChainIR | None:
    """Normalize authored connected Sketch paths without native curve ids."""
    if isinstance(shape, OpenSketchChainShape):
        sketch_name = shape.sketch_name
        orientation = shape.plane
        plane_offset = shape.offset
        segments = shape.segments
        if closed is True:
            return None
        plane_ir = _plane_ir(orientation, plane_offset)
        if plane_ir is None:
            return None
        chain_name = sketch_name
        is_closed = False
        profile_offset = (0, 0)
    elif _legacy_shape_kind(shape, "sketch_open_chain"):
        sketch_name, orientation, plane_offset, _start, segments = shape.data
        if closed is True:
            return None
        plane_ir = _plane_ir(orientation, plane_offset)
        if plane_ir is None:
            return None
        chain_name = sketch_name
        is_closed = False
        profile_offset = (0, 0)
    elif isinstance(shape, ConnectedProfileShape):
        if closed is False or name is None:
            return None
        segments = shape.segments
        plane_ir = _plane_ir(plane) if plane is not None else None
        if plane is not None and plane_ir is None:
            return None
        chain_name = name
        is_closed = True
        profile_offset = tuple(offset)
        if len(profile_offset) != 2:
            return None
    elif _legacy_shape_kind(shape, "connected_profile"):
        if closed is False or name is None:
            return None
        segments = shape.data[1]
        plane_ir = _plane_ir(plane) if plane is not None else None
        if plane is not None and plane_ir is None:
            return None
        chain_name = name
        is_closed = True
        profile_offset = tuple(offset)
        if len(profile_offset) != 2:
            return None
    else:
        return None

    semantic = []
    for segment in segments:
        kind = segment[0]
        if kind == "line":
            _kind, start, end = segment
            through = center = None
            clockwise = None
        elif kind == "arc_tangent":
            _kind, start, end = segment
            through = center = None
            clockwise = None
        elif kind == "arc_three_point":
            _kind, start, end, through = segment
            center = None
            clockwise = None
        elif kind == "arc_center_point":
            _kind, start, end, center, clockwise = segment
            through = None
        else:
            return None

        def shifted(point):
            if point is None:
                return None
            return tuple(
                _dim_add(point[index], profile_offset[index])
                for index in range(2)
            )

        try:
            semantic.append(
                SketchChainSegmentIR(
                    kind=kind,
                    start=shifted(start),
                    end=shifted(end),
                    through=shifted(through),
                    center=shifted(center),
                    clockwise=clockwise,
                )
            )
        except ValueError:
            return None

    try:
        return SketchChainIR(
            name=chain_name,
            plane=plane_ir,
            segments=tuple(semantic),
            closed=is_closed,
        )
    except ValueError:
        return None


def _sketch_graph_profile_ir(
    sketch,
    profile: Shape,
    profile_anchor,
    offset,
) -> SketchGraphEntityIR | None:
    if isinstance(profile, TextProfileShape):
        if profile_anchor is not None:
            return None
        text, height, font = profile.text, profile.height, profile.font
        try:
            return TextEntityIR(
                text=text,
                height=height,
                font=font,
                position=tuple(offset),
            )
        except (TypeError, ValueError):
            return None

    if _legacy_shape_kind(profile, "text"):
        if profile_anchor is not None:
            return None
        text, height, font = profile.data
        try:
            return TextEntityIR(
                text=text,
                height=height,
                font=font,
                position=tuple(offset),
            )
        except (TypeError, ValueError):
            return None

    if (
        isinstance(profile, ConnectedProfileShape)
        or _legacy_shape_kind(profile, "connected_profile")
    ):
        if profile_anchor is not None:
            return None
        return _sketch_chain_ir(
            profile,
            closed=True,
            name=sketch.name,
            plane=sketch.plane,
            offset=offset,
        )

    semantic_plane = sketch.plane
    if semantic_plane is None and isinstance(profile, PolygonProfileShape):
        semantic_plane = profile.plane
    elif semantic_plane is None and _legacy_shape_kind(profile, "polygon"):
        semantic_plane = profile.data[1]
    if semantic_plane is None:
        semantic_plane = "XY"
    return _profile_ir_from_shape(
        profile,
        profile_anchor,
        offset,
        semantic_plane,
    )

