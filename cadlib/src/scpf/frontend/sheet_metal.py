"""Own typed sheet-metal authoring history.

Inputs: typed shapes, sheet rules, edges/profiles and sheet-operation parameters.
Outputs: immutable sheet-base, fold, flange, hem and related frontend history objects.
Lifecycle: Active frontend owner.
"""

from math import isfinite

from .scalars import _pv
from .shape import TypedShape, _legacy_shape_kind


class SheetBaseShape(TypedShape):
    """Create sheet material from one completed standalone Sketch."""

    def __init__(
        self,
        sketch_name,
        plane,
        origin,
        plane_offset,
        profiles,
        operations,
        thickness,
        bend_radius,
        k_factor,
        rule_name,
    ):
        profiles = tuple(profiles)
        operations = tuple(operations)
        object.__setattr__(self, "sketch_name", sketch_name)
        object.__setattr__(self, "plane", plane)
        object.__setattr__(self, "origin", origin)
        object.__setattr__(self, "plane_offset", plane_offset)
        object.__setattr__(self, "profiles", profiles)
        object.__setattr__(self, "operations", operations)
        object.__setattr__(self, "thickness", thickness)
        object.__setattr__(self, "bend_radius", bend_radius)
        object.__setattr__(self, "k_factor", k_factor)
        object.__setattr__(self, "rule_name", rule_name)
        super().__init__(
            "sheet_base",
            (
                sketch_name,
                plane,
                origin,
                plane_offset,
                profiles,
                operations,
                thickness,
                bend_radius,
                k_factor,
                rule_name,
            ),
        )


class SheetContourFlangeShape(TypedShape):
    def __init__(
        self, contour, distance, thickness, bend_radius, k_factor,
        rule_name, flip, reverse,
    ):
        object.__setattr__(self, "contour", contour)
        object.__setattr__(self, "distance", distance)
        object.__setattr__(self, "thickness", thickness)
        object.__setattr__(self, "bend_radius", bend_radius)
        object.__setattr__(self, "k_factor", k_factor)
        object.__setattr__(self, "rule_name", rule_name)
        object.__setattr__(self, "flip", flip)
        object.__setattr__(self, "reverse", reverse)
        super().__init__(
            "sheet_contour_flange",
            (
                contour, distance, thickness, bend_radius, k_factor,
                rule_name, flip, reverse,
            ),
        )


class SheetEdgeFlangeShape(TypedShape):
    def __init__(
        self, source, edges, height, angle, height_from, position, flip,
    ):
        edges = tuple(edges)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "edges", edges)
        object.__setattr__(self, "height", height)
        object.__setattr__(self, "angle", angle)
        object.__setattr__(self, "height_from", height_from)
        object.__setattr__(self, "position", position)
        object.__setattr__(self, "flip", flip)
        super().__init__(
            "sheet_edge_flange",
            (source, edges, height, angle, height_from, position, flip),
        )


class SheetPerforateShape(TypedShape):
    def __init__(self, source, diameter, pitch, margin, pattern):
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "diameter", diameter)
        object.__setattr__(self, "pitch", pitch)
        object.__setattr__(self, "margin", margin)
        object.__setattr__(self, "pattern", pattern)
        super().__init__(
            "sheet_perforate",
            (source, diameter, pitch, margin, pattern),
        )


class SheetPathFlangeShape(TypedShape):
    def __init__(self, source, edge, path, radius):
        edge = tuple(edge)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "edge", edge)
        object.__setattr__(self, "path", path)
        object.__setattr__(self, "radius", radius)
        super().__init__("sheet_path_flange", (source, edge, path, radius))


class SheetHemShape(TypedShape):
    def __init__(self, source, edges, length, gap, flip):
        edges = tuple(edges)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "edges", edges)
        object.__setattr__(self, "length", length)
        object.__setattr__(self, "gap", gap)
        object.__setattr__(self, "flip", flip)
        super().__init__("sheet_hem", (source, edges, length, gap, flip))


class SheetFoldShape(TypedShape):
    def __init__(self, source, line, angle, fixed, position, flip):
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "line", line)
        object.__setattr__(self, "angle", angle)
        object.__setattr__(self, "fixed", fixed)
        object.__setattr__(self, "position", position)
        object.__setattr__(self, "flip", flip)
        super().__init__(
            "sheet_fold",
            (source, line, angle, fixed, position, flip),
        )


def _contour_flange_shape(
    contour,
    *,
    distance,
    thickness,
    bend_radius,
    k_factor=0.5,
    rule_name="Forge Sheet",
    flip=False,
    reverse=False,
):
    from .sketch import OpenSketchChainShape

    if not isinstance(contour, OpenSketchChainShape) and not _legacy_shape_kind(
        contour,
        "sketch_open_chain",
    ):
        raise ValueError(
            "contour_flange() requires a finished open connected Sketch chain"
        )

    distance_value = _pv(distance)
    if not isfinite(distance_value) or distance_value <= 0:
        raise ValueError("contour flange distance must be positive")

    thickness_value = _pv(thickness)
    if not isfinite(thickness_value) or thickness_value <= 0:
        raise ValueError("contour flange thickness must be positive")

    radius_value = _pv(bend_radius)
    if not isfinite(radius_value) or radius_value <= 0:
        raise ValueError("contour flange bend_radius must be positive")

    k_value = _pv(k_factor)
    if not isfinite(k_value) or not 0 < k_value < 1:
        raise ValueError("contour flange k_factor must be between 0 and 1")

    if not isinstance(rule_name, str) or not rule_name.strip():
        raise ValueError("contour flange rule_name must be non-empty")
    if not isinstance(flip, bool):
        raise TypeError("contour flange flip must be True or False")
    if not isinstance(reverse, bool):
        raise TypeError("contour flange reverse must be True or False")

    return SheetContourFlangeShape(
        contour,
        distance,
        thickness,
        bend_radius,
        k_factor,
        rule_name,
        flip,
        reverse,
    )


def _fixed_xyz_points(points, *, empty_message, point_message, value_message):
    if not isinstance(points, (list, tuple)) or not points:
        raise ValueError(empty_message)
    normalized = []
    for point in points:
        if not isinstance(point, (list, tuple)) or len(point) != 3:
            raise ValueError(point_message)
        values = []
        for coordinate in point:
            if (
                isinstance(coordinate, bool)
                or not isinstance(coordinate, (int, float))
                or not isfinite(coordinate)
            ):
                raise ValueError(value_message)
            values.append(float(coordinate))
        normalized.append(tuple(values))
    return tuple(normalized)


def _flange_shape(
    shape,
    *,
    edges,
    height,
    angle=90,
    height_from=None,
    position=None,
    flip=False,
):
    normalized_edges = _fixed_xyz_points(
        edges,
        empty_message="sheet flange edges must be a non-empty sequence of XYZ points",
        point_message="each sheet flange edge pick must have x, y and z",
        value_message="sheet flange edge picks must contain fixed finite numbers",
    )

    height_value = _pv(height)
    if not isfinite(height_value) or height_value <= 0:
        raise ValueError("sheet flange height must be positive")

    angle_value = _pv(angle)
    if not isfinite(angle_value) or angle_value == 0 or abs(angle_value) >= 180:
        raise ValueError("sheet flange angle must be non-zero and below 180 degrees")

    if height_from not in (None, "outer", "inner", "tangent"):
        raise ValueError(
            "sheet flange height_from must be outer, inner, tangent or None"
        )
    if position not in (
        None,
        "inside",
        "outside",
        "middle",
        "material_outside",
        "tangent",
    ):
        raise ValueError(
            "sheet flange position must be inside, outside, middle, "
            "material_outside, tangent or None"
        )
    if not isinstance(flip, bool):
        raise TypeError("sheet flange flip must be True or False")

    return SheetEdgeFlangeShape(
        shape,
        normalized_edges,
        height,
        angle,
        height_from,
        position,
        flip,
    )


def _perforate_shape(
    shape,
    *,
    diameter,
    pitch,
    margin=None,
    pattern="staggered",
):
    diameter_value = _pv(diameter)
    if not isfinite(diameter_value) or diameter_value <= 0:
        raise ValueError("sheet perforation diameter must be positive")

    pitch_value = _pv(pitch)
    if not isfinite(pitch_value) or pitch_value <= 0:
        raise ValueError("sheet perforation pitch must be positive")

    if margin is not None:
        margin_value = _pv(margin)
        if not isfinite(margin_value) or margin_value <= 0:
            raise ValueError(
                "sheet perforation margin must be positive when provided"
            )

    if pattern not in ("staggered", "square"):
        raise ValueError("sheet perforation pattern must be staggered or square")

    return SheetPerforateShape(shape, diameter, pitch, margin, pattern)


def _path_flange_shape(shape, *, edge, path, radius=None):
    if not isinstance(edge, (list, tuple)) or len(edge) != 3:
        raise ValueError("sheet path flange edge must have x, y and z")
    normalized_edge = []
    for coordinate in edge:
        if (
            isinstance(coordinate, bool)
            or not isinstance(coordinate, (int, float))
            or not isfinite(coordinate)
        ):
            raise ValueError(
                "sheet path flange edge must contain fixed finite numbers"
            )
        normalized_edge.append(float(coordinate))

    from .sketch import OpenSketchChainShape

    if isinstance(path, OpenSketchChainShape):
        segments = path.segments
    elif _legacy_shape_kind(path, "sketch_open_chain"):
        segments = path.data[4]
    else:
        raise ValueError(
            "sheet path flange path must be a finished open connected Sketch chain"
        )
    if not segments or any(segment[0] != "line" for segment in segments):
        raise ValueError(
            "sheet path flange currently requires a non-empty line-only Sketch chain"
        )

    if radius is not None:
        radius_value = _pv(radius)
        if not isfinite(radius_value) or radius_value <= 0:
            raise ValueError(
                "sheet path flange radius must be positive when provided"
            )

    return SheetPathFlangeShape(
        shape,
        tuple(normalized_edge),
        path,
        radius,
    )


def _hem_shape(shape, *, edges, length, gap=None, flip=False):
    normalized_edges = _fixed_xyz_points(
        edges,
        empty_message="sheet hem edges must be a non-empty sequence of XYZ points",
        point_message="each sheet hem edge pick must have x, y and z",
        value_message="sheet hem edge picks must contain fixed finite numbers",
    )

    length_value = _pv(length)
    if not isfinite(length_value) or length_value <= 0:
        raise ValueError("sheet hem length must be positive")

    if gap is not None:
        gap_value = _pv(gap)
        if not isfinite(gap_value) or gap_value <= 0:
            raise ValueError("sheet hem gap must be positive when provided")

    if not isinstance(flip, bool):
        raise TypeError("sheet hem flip must be True or False")

    return SheetHemShape(shape, normalized_edges, length, gap, flip)


def _fold_shape(
    shape,
    *,
    line,
    angle=90,
    fixed=None,
    position="centerline",
    flip=False,
):
    from .sketch import OpenSketchChainShape

    if isinstance(line, OpenSketchChainShape):
        segments = line.segments
        if len(segments) != 1 or segments[0][0] != "line":
            raise ValueError(
                "fold Sketch line must contain exactly one straight line"
            )
        fold_line = line
    elif _legacy_shape_kind(line, "sketch_open_chain"):
        _name, _plane, _offset, _start, segments = line.data
        if len(segments) != 1 or segments[0][0] != "line":
            raise ValueError(
                "fold Sketch line must contain exactly one straight line"
            )
        fold_line = line
    elif isinstance(line, TypedShape):
        raise ValueError(
            "fold line Shape must be returned by Sketch.line(...)"
        )
    else:
        if not isinstance(line, (list, tuple)) or len(line) != 2:
            raise ValueError(
                "fold line must contain exactly two points or use Sketch.line(...)"
            )

        def point3(value, label):
            if not isinstance(value, (list, tuple)) or len(value) not in (2, 3):
                raise ValueError(f"{label} must be an XY or XYZ point")
            result = tuple(value) if len(value) == 3 else (value[0], value[1], 0)
            if not all(
                isinstance(value, (int, float)) and not isinstance(value, bool)
                for value in result
            ):
                raise ValueError(
                    f"{label} coordinates must be fixed numbers; "
                    "associative fold lines require Sketch.line(...)"
                )
            if not all(isfinite(value) for value in result):
                raise ValueError(f"{label} must contain finite coordinates")
            return result

        p0 = point3(line[0], "fold line point")
        p1 = point3(line[1], "fold line point")
        if tuple(_pv(value) for value in p0) == tuple(_pv(value) for value in p1):
            raise ValueError("fold line points must be different")
        fold_line = (p0, p1)

    value = _pv(angle)
    if not isfinite(value) or value == 0 or abs(value) >= 180:
        raise ValueError("fold angle must be non-zero and below 180 degrees")

    if position not in ("centerline", "start", "end", "mould"):
        raise ValueError("fold position must be centerline, start, end or mould")
    if not isinstance(flip, bool):
        raise TypeError("fold flip must be True or False")

    def fixed_point3(value):
        if not isinstance(value, (list, tuple)) or len(value) not in (2, 3):
            raise ValueError("fold fixed must be an XY or XYZ point")
        result = tuple(value) if len(value) == 3 else (value[0], value[1], 0)
        if not all(
            isinstance(item, (int, float)) and not isinstance(item, bool)
            for item in result
        ):
            raise ValueError("fold fixed coordinates must be fixed numbers")
        if not all(isfinite(item) for item in result):
            raise ValueError("fold fixed must contain finite coordinates")
        return result

    fixed_point = None if fixed is None else fixed_point3(fixed)
    return SheetFoldShape(
        shape,
        fold_line,
        angle,
        fixed_point,
        position,
        flip,
    )


__all__ = [
    "SheetBaseShape",
    "SheetContourFlangeShape",
    "SheetEdgeFlangeShape",
    "SheetPerforateShape",
    "SheetPathFlangeShape",
    "SheetHemShape",
    "SheetFoldShape",
]
