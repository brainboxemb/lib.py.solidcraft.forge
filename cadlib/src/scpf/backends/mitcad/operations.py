"""Mitcad lowering for body operations, modifiers and translations."""
from __future__ import annotations

from math import isfinite

from ...compiler import ModelError, _require_positive
from ...core import (
    Expression,
    Parameter,
    Shape,
    _DirectionSelector,
    _dim_add,
    _box_corner_from_anchor,
    _cone_base_from_anchor,
    _native_dependencies,
    _native_expression,
    _plain_command_value,
    _pv as pv,
    _sphere_center_from_anchor,
    command_value,
    number_text,
    parameters_in,
)
from ...ir import (
    AxisLineIR,
    BooleanIR,
    BoxIR,
    ChamferIR,
    CircleProfileIR,
    ConfigurationIR,
    ConeIR,
    CylinderIR,
    ExtrudeIR,
    FaceBoundaryIR,
    FeatureRefIR,
    FilletIR,
    LegacyShapeIR,
    ModelIR,
    PlacementIR,
    PlaneIR,
    ParallelEdgeSetIR,
    PolygonProfileIR,
    RectangleProfileIR,
    RegionIR,
    RevolveIR,
    SketchRelationsIR,
    SketchSupportIR,
    SphereIR,
    SuppressionColumnIR,
    TranslationIR,
    _region_interior_point,
    normalize_shape,
    resolve_feature_ref,
)
from ...scalar_ir import (
    ScalarBinaryIR,
    ScalarLiteralIR,
    ScalarParameterRefIR,
    ScalarUnaryIR,
    is_affine_scalar_expression,
    scalar_parameter_names,
)


from .common import _parameter_commands, _role_command_value
from .primitives import _box_command, _csg_primitive_commands
from .configuration import _mitcad_configuration_commands
from .sketch import (
    _mitcad_sketch_plane,
    _sketch_relations_transport,
    _mitcad_revolve_axis,
)

FORMAT = "scpf-mitcad"
VERSION = 1

_FACE_NORMALS = {
    "top": [0, 0, 1],
    "bottom": [0, 0, -1],
    "left": [-1, 0, 0],
    "right": [1, 0, 0],
    "front": [0, -1, 0],
    "back": [0, 1, 0],
}


def _boolean_command_plan(
    node: BooleanIR,
    name: str,
    *,
    path: tuple[str, ...] = ("root",),
) -> tuple[list[dict], dict[tuple[str, ...], int]]:
    """Lower Boolean history and map semantic paths to native feature commands."""
    commands: list[dict] = []
    feature_indexes: dict[tuple[str, ...], int] = {}

    target_path = (*path, "target")
    if isinstance(node.target, BooleanIR):
        target_commands, target_indexes = _boolean_command_plan(
            node.target,
            name,
            path=target_path,
        )
        commands.extend(target_commands)
        feature_indexes.update(target_indexes)
    elif isinstance(node.target, PlacementIR):
        target_commands, relative_feature = _csg_primitive_commands(
            node.target,
            f"{name}Base",
            "new_body",
            path=target_path,
        )
        start = len(commands)
        commands.extend(target_commands)
        feature_indexes[target_path] = start + relative_feature
    elif isinstance(node.target, ExtrudeIR):
        target_commands = _extrude_commands(
            node.target, f"{name}Base", path=target_path,
        )
        start = len(commands)
        commands.extend(target_commands)
        feature_indexes[target_path] = start + len(target_commands) - 1
    else:
        raise ModelError("Mitcad BooleanIR has unsupported target")

    tool_path = (*path, "tool")
    if isinstance(node.tool, PlacementIR):
        tool_commands, relative_feature = _csg_primitive_commands(
            node.tool,
            f"{name}{node.operation.title()}{len(commands)}",
            node.operation,
            path=tool_path,
        )
    elif isinstance(node.tool, ExtrudeIR):
        tool_commands = _extrude_commands(
            node.tool,
            f"{name}{node.operation.title()}{len(commands)}",
            operation=node.operation,
            path=tool_path,
        )
        relative_feature = len(tool_commands) - 1
    else:
        raise ModelError(
            "Mitcad BooleanIR has unsupported typed tool "
            f"{type(node.tool).__name__}"
        )
    start = len(commands)
    commands.extend(tool_commands)
    feature_index = start + relative_feature
    feature_indexes[tool_path] = feature_index
    # The Boolean operation itself is authored by the tool feature command.
    feature_indexes[path] = feature_index

    return commands, feature_indexes


def _boolean_commands(node: BooleanIR, name: str) -> list[dict]:
    """Return native Boolean commands without exposing helper-layout metadata."""
    return _boolean_command_plan(node, name)[0]


def _boolean_feature_command_index(
    root: BooleanIR,
    reference: FeatureRefIR,
) -> int:
    """Map semantic FeatureRefIR to the native semantic feature command."""
    resolve_feature_ref(root, reference)
    _commands, feature_indexes = _boolean_command_plan(
        root,
        "FeatureLayout",
    )
    try:
        return feature_indexes[reference.path]
    except KeyError as exc:
        raise ModelError(
            f"Mitcad semantic feature path {reference.path!r} has no native feature"
        ) from exc


_PLANE_NORMAL_INDEX = {"XY": 2, "XZ": 1, "YZ": 0}


def _rectangle_profile_transport(profile: RectangleProfileIR):
    """Lower one Rectangle profile with native size and center constraints."""
    _require_positive(profile.width, "rectangle width")
    _require_positive(profile.depth, "rectangle depth")

    center = tuple(float(pv(value)) for value in profile.center)
    center_values = [center[0], center[1]]
    half_width = pv(profile.width) / 2.0
    half_depth = pv(profile.depth) / 2.0
    parameterized_center = any(
        parameters_in(value)
        for value in profile.center
    )

    if parameterized_center:
        entities = [
            {"id": "p1", "type": "point", "at": [0.0, 0.0], "fixed": True},
            {"id": "p2", "type": "point", "at": center_values},
            {
                "id": "p3",
                "type": "point",
                "at": [center[0] - half_width, center[1] - half_depth],
            },
            {
                "id": "p4",
                "type": "point",
                "at": [center[0] + half_width, center[1] - half_depth],
            },
            {
                "id": "p5",
                "type": "point",
                "at": [center[0] + half_width, center[1] + half_depth],
            },
            {
                "id": "p6",
                "type": "point",
                "at": [center[0] - half_width, center[1] + half_depth],
            },
            {"id": "c7", "type": "line", "start": "p3", "end": "p4"},
            {"id": "c8", "type": "line", "start": "p4", "end": "p5"},
            {"id": "c9", "type": "line", "start": "p5", "end": "p6"},
            {"id": "c10", "type": "line", "start": "p6", "end": "p3"},
        ]
        constraints = [
            {"id": "k11", "type": "horizontal", "line": "c7"},
            {"id": "k12", "type": "vertical", "line": "c8"},
            {"id": "k13", "type": "horizontal", "line": "c9"},
            {"id": "k14", "type": "vertical", "line": "c10"},
        ]
        dimensions = [
            {
                "id": "k15",
                "type": "length",
                "line": "c7",
                "value": command_value(profile.width),
            },
            {
                "id": "k16",
                "type": "length",
                "line": "c8",
                "value": command_value(profile.depth),
            },
            {
                "id": "k17",
                "type": "horizontal_distance",
                "a": "p1",
                "b": "p2",
                "signed": True,
                "value": command_value(profile.center[0]),
            },
            {
                "id": "k18",
                "type": "vertical_distance",
                "a": "p1",
                "b": "p2",
                "signed": True,
                "value": command_value(profile.center[1]),
            },
            {
                "id": "k19",
                "type": "horizontal_distance",
                "a": "p2",
                "b": "p3",
                "signed": True,
                "value": command_value(-profile.width / 2),
            },
            {
                "id": "k20",
                "type": "vertical_distance",
                "a": "p2",
                "b": "p3",
                "signed": True,
                "value": command_value(-profile.depth / 2),
            },
        ]
        return center_values, entities, constraints, dimensions

    entities = [
        {"id": "p1", "type": "point", "at": center_values, "fixed": True},
        {
            "id": "p2",
            "type": "point",
            "at": [center[0] - half_width, center[1] - half_depth],
        },
        {
            "id": "p3",
            "type": "point",
            "at": [center[0] + half_width, center[1] - half_depth],
        },
        {
            "id": "p4",
            "type": "point",
            "at": [center[0] + half_width, center[1] + half_depth],
        },
        {
            "id": "p5",
            "type": "point",
            "at": [center[0] - half_width, center[1] + half_depth],
        },
        {"id": "c6", "type": "line", "start": "p2", "end": "p3"},
        {"id": "c7", "type": "line", "start": "p3", "end": "p4"},
        {"id": "c8", "type": "line", "start": "p4", "end": "p5"},
        {"id": "c9", "type": "line", "start": "p5", "end": "p2"},
    ]
    constraints = [
        {"id": "k10", "type": "horizontal", "line": "c6"},
        {"id": "k11", "type": "vertical", "line": "c7"},
        {"id": "k12", "type": "horizontal", "line": "c8"},
        {"id": "k13", "type": "vertical", "line": "c9"},
    ]
    dimensions = [
        {
            "id": "k14",
            "type": "length",
            "line": "c6",
            "value": command_value(profile.width),
        },
        {
            "id": "k15",
            "type": "length",
            "line": "c7",
            "value": command_value(profile.depth),
        },
        {
            "id": "k16",
            "type": "horizontal_distance",
            "a": "p1",
            "b": "p2",
            "signed": True,
            "value": command_value(-profile.width / 2),
        },
        {
            "id": "k17",
            "type": "vertical_distance",
            "a": "p1",
            "b": "p2",
            "signed": True,
            "value": command_value(-profile.depth / 2),
        },
    ]
    return center_values, entities, constraints, dimensions

def _circle_transport(
    profiles: tuple[CircleProfileIR, ...] | list[CircleProfileIR],
) -> tuple[list[float], list[dict], list[dict]]:
    """Lower qualified Circle profiles while preserving center associativity."""
    if not profiles:
        raise ModelError("Mitcad Circle transport requires at least one profile")
    if any(not isinstance(profile, CircleProfileIR) for profile in profiles):
        raise ModelError("Mitcad Circle transport requires CircleProfileIR")

    for profile in profiles:
        _require_positive(profile.diameter, "circle diameter")

    parameterized_center = any(
        parameters_in(value)
        for profile in profiles
        for value in profile.center
    )
    if parameterized_center and len(profiles) != 1:
        raise ModelError(
            "Mitcad parameterized Circle center currently requires one profile"
        )

    if parameterized_center:
        profile = profiles[0]
        center_values = [float(pv(value)) for value in profile.center]
        entities = [
            {
                "id": "p1",
                "type": "point",
                "at": [0.0, 0.0],
                "fixed": True,
            },
            {
                "id": "p2",
                "type": "point",
                "at": center_values,
            },
            {
                "id": "c3",
                "type": "circle",
                "center": "p2",
                "radius": pv(profile.diameter) / 2.0,
            },
        ]
        dimensions = [
            {
                "id": "k1",
                "type": "horizontal_distance",
                "a": "p1",
                "b": "p2",
                "signed": True,
                "value": command_value(profile.center[0]),
            },
            {
                "id": "k2",
                "type": "vertical_distance",
                "a": "p1",
                "b": "p2",
                "signed": True,
                "value": command_value(profile.center[1]),
            },
            {
                "id": "k3",
                "type": "diameter",
                "curve": "c3",
                "value": command_value(profile.diameter),
            },
        ]
        return center_values, entities, dimensions

    centers = [
        tuple(float(pv(value)) for value in profile.center)
        for profile in profiles
    ]
    center = centers[0]
    if any(
        abs(value - expected) > 1e-12
        for candidate in centers[1:]
        for value, expected in zip(candidate, center)
    ):
        raise ModelError(
            "Mitcad multi-circle Extrude requires one shared fixed center"
        )

    center_values = [center[0], center[1]]
    entities = [
        {
            "id": "p1",
            "type": "point",
            "at": center_values,
            "fixed": True,
        }
    ]
    dimensions = []
    for index, profile in enumerate(profiles, start=2):
        curve = f"c{index}"
        entities.append(
            {
                "id": curve,
                "type": "circle",
                "center": "p1",
                "radius": pv(profile.diameter) / 2.0,
            }
        )
        dimensions.append(
            {
                "id": f"k{index - 1}",
                "type": "diameter",
                "curve": curve,
                "value": command_value(profile.diameter),
            }
        )
    return center_values, entities, dimensions

def _fixed_polygon_transport(profile: PolygonProfileIR) -> list[dict]:
    """Lower one fixed Polygon profile to native point/line Sketch entities."""
    if any(
        parameters_in(value)
        for point in profile.points
        for value in point
    ):
        raise ModelError(
            "fixed Mitcad Polygon transport does not accept parameterized points"
        )

    point_ids = []
    entities = []
    for index, point in enumerate(profile.points, start=1):
        point_id = f"p{index}"
        point_ids.append(point_id)
        entities.append(
            {
                "id": point_id,
                "type": "point",
                "at": [pv(value) for value in point],
                "fixed": True,
            }
        )

    first_curve = len(point_ids) + 1
    for offset, start_id in enumerate(point_ids):
        end_id = point_ids[(offset + 1) % len(point_ids)]
        entities.append(
            {
                "id": f"c{first_curve + offset}",
                "type": "line",
                "start": start_id,
                "end": end_id,
            }
        )
    return entities


def _extrude_commands(
    node: ExtrudeIR,
    name: str,
    *,
    operation: str = "new_body",
    path: tuple[str, ...] | None = None,
) -> list[dict]:
    """Lower semantic Sketch/Profile + Extrude IR to native Mitcad features."""
    sketch = node.sketch
    if node.operation != "new_body" or node.target is not None or sketch.support is not None or node.through_all:
        raise ModelError("Mitcad ExtrudeIR requires standalone finite extrusion")
    if sketch.rotation is not None and any(sketch.rotation):
        raise ModelError("Mitcad ExtrudeIR does not support rotated sketches")
    sketch_binding = "sk" if path is None else "csg_sk_" + "_".join(path)
    plane_binding = "plane" if path is None else "csg_extrude_plane_" + "_".join(path)
    plane_commands, native_plane = _mitcad_sketch_plane(
        sketch.plane, binding=plane_binding,
    )
    if len(node.regions) != 1:
        raise ModelError("Mitcad Extrude IR requires one region")

    region = node.regions[0]
    if not isinstance(region, RegionIR):
        raise ModelError("Mitcad Extrude IR requires RegionIR")
    try:
        pick = _region_interior_point(sketch, region)
    except ValueError as exc:
        raise ModelError(str(exc)) from exc

    _require_positive(node.distance, "sketch extrusion distance")
    entities = []
    dimensions = []

    polygon = (
        len(sketch.profiles) == 1
        and isinstance(sketch.profiles[0], PolygonProfileIR)
    )
    rectangle = (
        len(sketch.profiles) == 1
        and isinstance(sketch.profiles[0], RectangleProfileIR)
    )
    if rectangle:
        if region != RegionIR(outer=0):
            raise ModelError(
                "Mitcad RectangleProfileIR currently requires its single region"
            )
        selector, entities, constraints, dimensions = _rectangle_profile_transport(
            sketch.profiles[0]
        )
        if node.direction == "symmetric":
            extent = {
                "type": "symmetric",
                "distance": command_value(node.distance),
                "full_length": True,
            }
        elif node.direction in ("positive", "negative"):
            extent = {
                "type": "distance",
                "distance": command_value(
                    -node.distance
                    if node.direction == "negative"
                    else node.distance
                ),
            }
        else:
            raise ModelError(
                "Mitcad RectangleProfileIR has unsupported Extrude direction"
            )
    elif polygon:
        if node.direction != "symmetric":
            raise ModelError(
                "Mitcad PolygonProfileIR currently requires symmetric extrusion"
            )
        profile = sketch.profiles[0]
        parameterized = any(
            parameters_in(value)
            for point in profile.points
            for value in point
        )
        if sketch.relations is not None:
            entities, constraints, dimensions = _sketch_relations_transport(
                sketch.relations
            )
        elif parameterized:
            raise ModelError(
                "parameterized Mitcad Polygon Extrude requires typed Sketch relations"
            )
        else:
            constraints = []
            entities = _fixed_polygon_transport(profile)

        selector = [pick[0], pick[1]]
        extent = {
            "type": "symmetric",
            "distance": command_value(node.distance),
            "full_length": True,
        }
    else:
        if node.direction not in ("positive", "negative"):
            raise ModelError(
                "Mitcad circle Extrude IR requires positive or negative direction"
            )

        profiles = []
        for profile in sketch.profiles:
            if not isinstance(profile, CircleProfileIR):
                raise ModelError(
                    "Mitcad Extrude IR requires one qualified profile family"
                )
            profiles.append(profile)

        center, entities, dimensions = _circle_transport(profiles)
        selector = (
            center
            if len(sketch.profiles) == 1
            else [pick[0], pick[1]]
        )
        extent = {
            "type": "distance",
            "distance": command_value(
                -node.distance
                if node.direction == "negative"
                else node.distance
            ),
        }

    sketch_definition = {
        "type": "sketch",
        "plane": native_plane,
        "entities": entities,
        "constraints": constraints if (polygon or rectangle) else [],
        "dimensions": dimensions,
    }
    extrude_definition = {
        "type": "extrude",
        "profiles": [
            {
                "sketch": {"ref": f"{sketch_binding}.uid"},
                "point": selector,
            }
        ],
        "extent": extent,
        "flip": False,
        "operation": operation,
        "participants": [],
    }
    return [
        *plane_commands,
        {
            "cmd": "add_feature",
            "as": sketch_binding,
            "name": sketch.name,
            "def": sketch_definition,
        },
        {
            "cmd": "add_feature",
            "name": name,
            "def": extrude_definition,
        },
    ]


def _attached_modifier_history_document(
    model: ModelIR,
    target,
    name: str,
    *,
    through_all_cut: bool,
):
    """Reuse one qualified modifier stage before fresh attached-Sketch binding."""
    if not through_all_cut:
        raise ModelError(
            "Mitcad attached modifier history currently requires TOP through-all cut"
        )

    if isinstance(target, ChamferIR):
        if (
            not isinstance(target.base, PlacementIR)
            or not isinstance(target.base.primitive, BoxIR)
            or not isinstance(target.edges, ParallelEdgeSetIR)
            or target.edges.axis != "Z"
            or target.distance2 is not None
            or target.flip
        ):
            raise ModelError(
                "Mitcad attached ChamferIR history currently requires one "
                "equal-distance Z-parallel Box chamfer followed by TOP through-all cut"
            )
        document, _dependencies = _chamfer_document(
            model,
            target,
            f"{name}Chamfer",
        )
        return document

    if isinstance(target, FilletIR):
        if (
            not isinstance(target.base, PlacementIR)
            or not isinstance(target.base.primitive, BoxIR)
            or not isinstance(target.edges, ParallelEdgeSetIR)
            or target.edges.axis != "Z"
        ):
            raise ModelError(
                "Mitcad attached FilletIR history currently requires one "
                "Z-parallel Box fillet followed by TOP through-all cut"
            )
        document, _dependencies = _fillet_document(
            model,
            target,
            f"{name}Fillet",
        )
        return document

    raise ModelError("Mitcad attached modifier history has unsupported target")


def _attached_top_extrude_document(
    model: ModelIR,
    node: ExtrudeIR,
    name: str,
):
    """Lower one bounded TOP-attached Sketch as replay-bound join/cut."""
    sketch = node.sketch
    support = sketch.support
    finite_join = (
        node.operation == "join"
        and not node.through_all
        and node.distance is not None
        and node.direction == "positive"
    )
    finite_cut = (
        node.operation == "cut"
        and not node.through_all
        and node.distance is not None
        and node.direction == "negative"
    )
    through_all_cut = (
        node.operation == "cut"
        and node.through_all
        and node.distance is None
        and node.direction == "negative"
    )
    if (
        not (finite_join or finite_cut or through_all_cut)
        or not isinstance(support, SketchSupportIR)
        or support.parent != "top"
        or node.target != support.target
    ):
        raise ModelError(
            "Mitcad attached ExtrudeIR currently requires positive finite join "
            "or negative finite/through-all cut semantics"
        )
    if model.configuration is not None:
        raise ModelError(
            "Mitcad attached ExtrudeIR configuration is outside the qualified slice"
        )
    if sketch.rotation is not None and any(sketch.rotation):
        raise ModelError("Mitcad attached ExtrudeIR does not support rotated sketches")
    target = node.target
    history_replay = []
    initial_commands = None
    if isinstance(target, ExtrudeIR):
        target_profile = (
            target.sketch.profiles[0]
            if len(target.sketch.profiles) == 1
            else None
        )
        common_target = (
            target.operation == "new_body"
            and target.target is None
            and target.sketch.support is None
            and not target.through_all
            and target.regions == (RegionIR(outer=0),)
        )
        qualified_circle_target = (
            common_target
            and isinstance(target_profile, CircleProfileIR)
        )
        qualified_rectangle_target = (
            common_target
            and isinstance(target_profile, RectangleProfileIR)
            and target.direction == "positive"
            and target.sketch.plane == PlaneIR("XY")
            and (
                target.sketch.rotation is None
                or not any(target.sketch.rotation)
            )
        )
        if not (qualified_circle_target or qualified_rectangle_target):
            raise ModelError(
                "Mitcad attached ExtrudeIR target currently requires one "
                "qualified standalone CircleProfileIR Extrude or one positive "
                "finite XY RectangleProfileIR Extrude"
            )
        base_commands = _extrude_commands(
            target,
            f"{name}Base",
            path=("root", "target"),
        )
    elif (
        (finite_join or finite_cut or through_all_cut)
        and isinstance(target, PlacementIR)
        and isinstance(target.primitive, BoxIR)
    ):
        base_commands = [_box_command(target, f"{name}Base")]
    elif isinstance(target, (ChamferIR, FilletIR)):
        history_document = _attached_modifier_history_document(
            model,
            target,
            name,
            through_all_cut=through_all_cut,
        )
        initial_commands = history_document["commands"]
        history_replay = history_document["replay"]
        base_commands = []
    else:
        raise ModelError(
            "Mitcad attached ExtrudeIR currently requires a qualified standalone "
            "Circle/Rectangle Extrude target, a Box target for qualified finite "
            "join/cut or through-all cut, or qualified modifier history"
        )

    if len(sketch.profiles) != 1 or node.regions != (RegionIR(outer=0),):
        raise ModelError(
            "Mitcad attached ExtrudeIR currently requires one qualified region"
        )

    profile = sketch.profiles[0]
    if isinstance(profile, CircleProfileIR):
        selector, entities, dimensions = _circle_transport((profile,))
        constraints = []
        if finite_join or finite_cut:
            _require_positive(node.distance, "attached sketch extrusion distance")
    elif (
        through_all_cut
        and isinstance(target, PlacementIR)
        and isinstance(target.primitive, BoxIR)
        and isinstance(profile, PolygonProfileIR)
    ):
        if sketch.relations is not None:
            raise ModelError(
                "Mitcad attached PolygonProfileIR currently requires fixed points"
            )
        entities = _fixed_polygon_transport(profile)
        constraints = []
        dimensions = []
        try:
            pick = _region_interior_point(sketch, node.regions[0])
        except ValueError as exc:
            raise ModelError(str(exc)) from exc
        selector = [pick[0], pick[1]]
    elif (
        (finite_join or finite_cut or through_all_cut)
        and isinstance(target, PlacementIR)
        and isinstance(target.primitive, BoxIR)
        and isinstance(profile, RectangleProfileIR)
    ):
        if sketch.relations is not None:
            raise ModelError(
                "Mitcad attached RectangleProfileIR currently requires "
                "the qualified dimension-defined profile"
            )
        selector, entities, constraints, dimensions = _rectangle_profile_transport(
            profile
        )
        if finite_join or finite_cut:
            _require_positive(node.distance, "attached sketch extrusion distance")
    else:
        raise ModelError(
            "Mitcad attached ExtrudeIR currently supports CircleProfileIR, "
            "fixed RectangleProfileIR for qualified Box finite/through-all operations, "
            "or fixed PolygonProfileIR for Box through-all cut"
        )

    attached_sketch_binding = "attached_sk"
    replay_commands = [
        {
            "cmd": "add_feature",
            "as": attached_sketch_binding,
            "name": sketch.name,
            "def": {
                "type": "sketch",
                "plane": {
                    "face": {"$mitcad_bind": "support_face"},
                    "body": {"$mitcad_bind": "body"},
                },
                "entities": entities,
                "constraints": constraints,
                "dimensions": dimensions,
            },
        },
        {
            "cmd": "add_feature",
            "name": name,
            "def": {
                "type": "extrude",
                "profiles": [
                    {
                        "sketch": {"ref": f"{attached_sketch_binding}.uid"},
                        "point": selector,
                    }
                ],
                "extent": (
                    {"type": "through_all"}
                    if through_all_cut
                    else {
                        "type": "distance",
                        "distance": command_value(node.distance),
                    }
                ),
                # TOP support faces outward along +Z. Both finite and
                # through-all cuts must travel inward into the participant;
                # finite join remains outward from the same face.
                "flip": finite_cut or through_all_cut,
                "operation": node.operation,
                "participants": [{"$mitcad_bind": "body"}],
            },
        },
    ]
    commands = (
        initial_commands
        if initial_commands is not None
        else [
            *_parameter_commands(model),
            *base_commands,
        ]
    )
    replay = [
        *history_replay,
        {
            "bind_single_body": "body",
            "bind_face": {
                "name": "support_face",
                "body": "body",
                "face": {
                    "surface": "plane",
                    "normal": _FACE_NORMALS["top"],
                    "normal_tolerance": 1e-6,
                },
            },
            "commands": replay_commands,
        }
    ]
    dependencies = _native_dependencies((commands, replay))
    return {
        "format": FORMAT,
        "version": VERSION,
        "backend": "mitcad",
        "commands": _plain_command_value(commands),
        "replay": _plain_command_value(replay),
    }, dependencies


def _revolve_commands(
    model: ModelIR,
    node: RevolveIR,
    name: str,
    *,
    participant=None,
    feature_binding: str | None = None,
) -> list[dict]:
    """Lower semantic RevolveIR to native Mitcad Sketch + Revolve."""
    sketch = node.sketch
    plane_commands, native_plane = _mitcad_sketch_plane(sketch.plane)
    if (
        len(sketch.profiles) != 1
        or not isinstance(sketch.profiles[0], PolygonProfileIR)
        or node.region != RegionIR(outer=0)
    ):
        raise ModelError("Mitcad RevolveIR requires one polygon region")
    if not isinstance(node.axis, AxisLineIR) or node.direction is not None:
        raise ModelError(
            "Mitcad RevolveIR requires one non-symmetric AxisLineIR"
        )
    if node.operation == "new_body":
        if node.target is not None or participant is not None:
            raise ModelError("new-body Mitcad RevolveIR must not have a target")
    elif node.operation == "cut":
        if (
            not isinstance(node.target, PlacementIR)
            or not isinstance(node.target.primitive, BoxIR)
            or participant is None
        ):
            raise ModelError(
                "Mitcad Revolve cut currently requires one bound Box participant"
            )
    else:
        raise ModelError(
            f"unsupported Mitcad Revolve operation {node.operation!r}"
        )

    try:
        pick = _region_interior_point(sketch, node.region)
    except ValueError as exc:
        raise ModelError(str(exc)) from exc

    sweep = pv(node.angle)
    if not isfinite(sweep) or sweep <= 0 or sweep > 360:
        raise ModelError(
            "sketch revolve angle must be above 0 and at most 360 degrees"
        )

    profile = sketch.profiles[0]
    parameterized = any(
        parameters_in(value)
        for point in profile.points
        for value in point
    )
    if sketch.relations is not None:
        entities, constraints, dimensions = _sketch_relations_transport(
            sketch.relations,
            model=model,
        )
    elif parameterized:
        raise ModelError(
            "parameterized Mitcad Polygon Revolve requires typed Sketch relations"
        )
    else:
        point_ids = []
        entities = []
        for index, point in enumerate(profile.points, start=1):
            point_id = f"p{index}"
            point_ids.append(point_id)
            entities.append({
                "id": point_id,
                "type": "point",
                "at": [pv(value) for value in point],
                "fixed": True,
            })
        first_curve = len(point_ids) + 1
        for offset, start_id in enumerate(point_ids):
            end_id = point_ids[(offset + 1) % len(point_ids)]
            entities.append({
                "id": f"c{first_curve + offset}",
                "type": "line",
                "start": start_id,
                "end": end_id,
            })
        constraints = []
        dimensions = []

    native_axis = _mitcad_revolve_axis(
        node,
        entities,
        constraints,
        dimensions,
    )

    if parameters_in(node.angle):
        extent = {
            "type": "angle",
            "angle": _role_command_value(model, node.angle, "angle"),
        }
    elif abs(sweep - 360.0) <= 1e-12:
        extent = {"type": "full"}
    else:
        extent = {"type": "angle", "angle": f"{number_text(sweep)} deg"}

    revolve_definition = {
        "type": "revolve",
        "profiles": [{
            "sketch": {"ref": "sk.uid"},
            "point": [pick[0], pick[1]],
        }],
        "axis": native_axis,
        "extent": extent,
        "operation": node.operation,
    }
    if node.operation == "cut":
        revolve_definition["participants"] = [participant]

    return [
        *plane_commands,
        {
            "cmd": "add_feature",
            "as": "sk",
            "name": sketch.name,
            "def": {
                "type": "sketch",
                "plane": native_plane,
                "entities": entities,
                "constraints": constraints,
                "dimensions": dimensions,
            },
        },
        {
            **({"as": feature_binding} if feature_binding is not None else {}),
            "cmd": "add_feature",
            "name": name,
            "def": revolve_definition,
        },
    ]


def _revolve_cut_document(
    model: ModelIR,
    node: RevolveIR,
    name: str,
):
    """Bind the existing target body at runtime before one native Revolve cut."""
    if (
        node.operation != "cut"
        or not isinstance(node.target, PlacementIR)
        or not isinstance(node.target.primitive, BoxIR)
    ):
        raise ModelError(
            "Mitcad Revolve cut currently requires one typed Box target"
        )

    commands = [
        *_parameter_commands(model),
        _box_command(node.target, f"{name}Base"),
    ]
    feature_binding = (
        "configured_feature"
        if model.configuration is not None
        else None
    )
    replay_commands = _revolve_commands(
        model,
        node,
        name,
        participant={"$mitcad_bind": "body"},
        feature_binding=feature_binding,
    )
    if model.configuration is not None:
        replay_commands.extend(
            _mitcad_configuration_commands(
                model,
                model.configuration,
                feature_binding=feature_binding,
            )
        )
    replay = [
        {
            "bind_single_body": "body",
            "commands": replay_commands,
        }
    ]
    dependencies = _native_dependencies((commands, replay))
    return {
        "format": FORMAT,
        "version": VERSION,
        "backend": "mitcad",
        "commands": _plain_command_value(commands),
        "replay": _plain_command_value(replay),
    }, dependencies


def _fillet_document(
    model: ModelIR,
    node: FilletIR,
    name: str,
    *,
    tool: PlacementIR | None = None,
):
    """Lower semantic Fillet through replay-bound native topology."""
    if (
        not isinstance(node.base, PlacementIR)
        or not isinstance(node.base.primitive, BoxIR)
    ):
        raise ModelError("Mitcad FilletIR currently requires a Box base")

    if isinstance(node.edges, ParallelEdgeSetIR):
        if node.edges.axis != "Z":
            raise ModelError(
                "Mitcad FilletIR parallel edges currently require Z"
            )
        edge_binding_name = "parallel_edges"
        edge_binding_key = "bind_parallel_edges"
        edge_binding = {
            "name": edge_binding_name,
            "body": "body",
            "axis": node.edges.axis,
            "expected": 4,
        }
    elif isinstance(node.edges, FaceBoundaryIR):
        if node.edges.faces != ("top",):
            raise ModelError(
                "Mitcad FilletIR face boundary currently requires TOP"
            )
        edge_binding_name = "edges"
        edge_binding_key = "bind_face_boundary_edges"
        edge_binding = {
            "name": edge_binding_name,
            "body": "body",
            "face": {
                "surface": "plane",
                "normal": _FACE_NORMALS["top"],
                "normal_tolerance": 1e-6,
            },
        }
    else:
        raise ModelError("Mitcad FilletIR has unsupported edge semantics")

    _require_positive(node.radius, "fillet radius")
    if model.configuration is not None:
        raise ModelError(
            "Mitcad FilletIR configuration is outside the qualified slice"
        )

    commands = [
        *_parameter_commands(model),
        _box_command(node.base, f"{name}Base"),
    ]
    replay_commands = [
        {
            "cmd": "add_feature",
            "name": f"{name}Fillet" if tool is not None else name,
            "def": {
                "type": "fillet",
                "body": {"$mitcad_bind": "body"},
                "edges": {"$mitcad_bind": edge_binding_name},
                "radius": command_value(node.radius),
            },
        }
    ]

    if tool is not None:
        if not isinstance(node.edges, ParallelEdgeSetIR):
            raise ModelError(
                "Mitcad face-boundary FilletIR remains standalone"
            )
        if not isinstance(tool.primitive, ConeIR):
            raise ModelError(
                "Mitcad FilletIR Boolean composition currently requires ConeIR"
            )
        tool_commands, _feature_index = _csg_primitive_commands(
            tool,
            f"{name}Join",
            "join",
            path=("root", "tool"),
        )
        replay_commands.extend(tool_commands)

    replay_stage = {
        "bind_single_body": "body",
        edge_binding_key: edge_binding,
        "commands": replay_commands,
    }
    replay = [replay_stage]
    dependencies = _native_dependencies((commands, replay))
    return {
        "format": FORMAT,
        "version": VERSION,
        "backend": "mitcad",
        "commands": _plain_command_value(commands),
        "replay": _plain_command_value(replay),
    }, dependencies


def _chamfer_document(
    model: ModelIR,
    node: ChamferIR,
    name: str,
):
    _require_positive(node.distance, "chamfer distance")
    if node.distance2 is not None:
        _require_positive(node.distance2, "chamfer distance2")
    if node.flip and node.distance2 is None:
        raise ModelError("Mitcad ChamferIR flip requires distance2")

    asymmetric = node.distance2 is not None
    if isinstance(node.edges, ParallelEdgeSetIR):
        if node.edges.axis != "Z":
            raise ModelError(
                "Mitcad ChamferIR parallel edges currently require Z"
            )
        if asymmetric or node.flip:
            raise ModelError(
                "Mitcad parallel-edge ChamferIR currently requires equal distance"
            )
        if (
            not isinstance(node.base, PlacementIR)
            or not isinstance(node.base.primitive, BoxIR)
        ):
            raise ModelError(
                "Mitcad parallel-edge ChamferIR currently requires a Box base"
            )
        edge_binding_name = "parallel_edges"
        replay_binding_key = "bind_parallel_edges"
        replay_binding = {
            "name": edge_binding_name,
            "body": "body",
            "axis": node.edges.axis,
            "expected": 4,
        }
    elif isinstance(node.edges, FaceBoundaryIR):
        if not node.edges.faces:
            raise ModelError("Mitcad face-boundary chamfer has no Faces values")
        if asymmetric and node.edges.faces != ("top",):
            raise ModelError(
                "Mitcad asymmetric ChamferIR currently requires one TOP face boundary"
            )

        face_queries = []
        for face in node.edges.faces:
            try:
                normal = _FACE_NORMALS[face]
            except KeyError as exc:
                raise ModelError(
                    f"Mitcad backend does not support Forge face {face!r}"
                ) from exc
            face_queries.append(
                {
                    "surface": "plane",
                    "normal": normal,
                    "normal_tolerance": 1e-6,
                }
            )

        edge_binding_name = "edges"
        replay_binding_key = "bind_face_boundary_edges"
        replay_binding = {
            "name": edge_binding_name,
            "body": "body",
        }
        if len(face_queries) == 1:
            # Keep the already-qualified v1 transport spelling stable.
            replay_binding["face"] = face_queries[0]
        else:
            replay_binding["faces"] = face_queries
    else:
        raise ModelError("Mitcad ChamferIR has unsupported edge semantics")

    if isinstance(node.base, PlacementIR):
        if not isinstance(node.base.primitive, BoxIR):
            raise ModelError(
                "Mitcad ChamferIR placement base currently requires BoxIR"
            )
        base_commands = [_box_command(node.base, f"{name}Base")]
    elif isinstance(node.base, ExtrudeIR):
        if isinstance(node.edges, ParallelEdgeSetIR):
            raise ModelError(
                "Mitcad parallel-edge ChamferIR currently requires a Box base"
            )
        if asymmetric or node.flip:
            raise ModelError(
                "Mitcad asymmetric ChamferIR currently requires a BoxIR base"
            )
        base_commands = _extrude_commands(node.base, f"{name}Base")
    else:
        raise ModelError("Mitcad ChamferIR has unsupported typed base")

    if asymmetric:
        # Native v0.70.0 needs the actual selected face name to orient
        # two-distance chamfer deterministically. This binding is replay-only
        # backend transport; the semantic IR still contains Faces.TOP.
        replay_binding["face_name"] = "reference_face"
        size = {
            "type": "two_distances",
            "distance1": command_value(node.distance),
            "distance2": command_value(node.distance2),
        }
        chamfer_set = {
            "edges": {"$mitcad_bind": edge_binding_name},
            "size": size,
            "reference_face": {"$mitcad_bind": "reference_face"},
        }
        if node.flip:
            chamfer_set["flip"] = True
        chamfer_def = {
            "type": "chamfer",
            "body": {"$mitcad_bind": "body"},
            "sets": [chamfer_set],
        }
    else:
        chamfer_def = {
            "type": "chamfer",
            "body": {"$mitcad_bind": "body"},
            "edges": {"$mitcad_bind": edge_binding_name},
            "size": {
                "type": "equal_distance",
                "distance": command_value(node.distance),
            },
        }

    commands = [
        *_parameter_commands(model),
        *base_commands,
    ]
    replay = [
        {
            "bind_single_body": "body",
            replay_binding_key: replay_binding,
            "commands": [
                {
                    "cmd": "add_feature",
                    "name": name,
                    "def": chamfer_def,
                }
            ],
        }
    ]
    dependencies = _native_dependencies((commands, replay))
    return {
        "format": FORMAT,
        "version": VERSION,
        "backend": "mitcad",
        "commands": _plain_command_value(commands),
        "replay": _plain_command_value(replay),
    }, dependencies


def _translated_body_ir(node, offset):
    """Materialize TranslationIR into Mitcad's existing typed CSG placements."""
    if isinstance(node, TranslationIR):
        combined = tuple(
            _dim_add(node.offset[index], offset[index])
            for index in range(3)
        )
        return _translated_body_ir(node.body, combined)
    if isinstance(node, PlacementIR):
        return PlacementIR(
            primitive=node.primitive,
            point=tuple(
                _dim_add(node.point[index], offset[index])
                for index in range(3)
            ),
            anchor=node.anchor,
            explicit=True,
        )
    if isinstance(node, BooleanIR):
        return BooleanIR(
            operation=node.operation,
            target=_translated_body_ir(node.target, offset),
            tool=_translated_body_ir(node.tool, offset),
        )
    raise ModelError(
        "Mitcad TranslationIR supports primitive/Boolean CSG bodies only"
    )


def _materialize_translations(node):
    """Remove semantic TranslationIR wrappers only for native lowering."""
    if isinstance(node, TranslationIR):
        return _translated_body_ir(
            _materialize_translations(node.body),
            node.offset,
        )
    if isinstance(node, BooleanIR):
        return BooleanIR(
            operation=node.operation,
            target=_materialize_translations(node.target),
            tool=_materialize_translations(node.tool),
        )
    return node


def _contains_translation(node) -> bool:
    if isinstance(node, TranslationIR):
        return True
    if isinstance(node, BooleanIR):
        return (
            _contains_translation(node.target)
            or _contains_translation(node.tool)
        )
    return False
