"""Sheet-metal normalization.

Private normalization module behind :mod:`scpf.ir`.
"""
from __future__ import annotations

from ...frontend.shape import Shape, _legacy_shape_kind
from ...frontend.sketch import ConnectedProfileShape
from ...frontend.sheet_metal import (
    SheetBaseShape,
    SheetContourFlangeShape,
    SheetEdgeFlangeShape,
    SheetFoldShape,
    SheetHemShape,
    SheetPathFlangeShape,
    SheetPerforateShape,
)
from ..base import BodyIR
from ..body import BooleanIR, ShellIR
from ..features import CircularPatternIR, HoleIR, PlasticFeatureIR, RectangularPatternIR
from ..operations import ChamferIR, FilletIR
from ..sheet_metal import (
    SheetBaseIR,
    SheetBodyIR,
    SheetContourFlangeIR,
    SheetEdgeFlangeIR,
    SheetFoldIR,
    SheetHemIR,
    SheetPathFlangeIR,
    SheetPerforateIR,
    SheetRuleIR,
)
from ..sketch import PlaneIR, SketchIR
from .body import _normalize_node
from .profiles import _profile_ir_from_shape
from .sketch import _sketch_chain_ir

def _sheet_rule_ir(
    name,
    thickness,
    bend_radius,
    k_factor,
) -> SheetRuleIR | None:
    try:
        return SheetRuleIR(
            name=name,
            thickness=thickness,
            bend_radius=bend_radius,
            k_factor=k_factor,
        )
    except ValueError:
        return None


def _portable_sheet_base(shape: Shape) -> SheetBaseIR | None:
    if isinstance(shape, SheetBaseShape):
        sketch_name = shape.sketch_name
        plane = shape.plane
        origin = shape.origin
        plane_offset = shape.plane_offset
        profiles = shape.profiles
        operations = shape.operations
        thickness = shape.thickness
        bend_radius = shape.bend_radius
        k_factor = shape.k_factor
        rule_name = shape.rule_name
    elif _legacy_shape_kind(shape, "sheet_base"):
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
        ) = shape.data
    else:
        return None
    if (
        plane != "XY"
        or origin is not None
        or plane_offset is not None
        or operations
        or len(profiles) != 1
    ):
        return None

    rule = _sheet_rule_ir(rule_name, thickness, bend_radius, k_factor)
    if rule is None:
        return None

    profile, profile_anchor, offset = profiles[0]
    if (
        isinstance(profile, ConnectedProfileShape)
        or _legacy_shape_kind(profile, "connected_profile")
    ):
        if profile_anchor is not None:
            return None
        blank = _sketch_chain_ir(
            profile,
            closed=True,
            name=sketch_name,
            plane=plane,
            offset=offset,
        )
    else:
        semantic = _profile_ir_from_shape(
            profile,
            profile_anchor,
            offset,
            plane,
        )
        if semantic is None:
            return None
        blank = SketchIR(
            name=sketch_name,
            plane=PlaneIR("XY"),
            profiles=(semantic,),
        )
    if blank is None:
        return None
    try:
        return SheetBaseIR(blank=blank, rule=rule)
    except ValueError:
        return None


def _is_sheet_history(node: BodyIR) -> bool:
    """Return whether a typed body history originates from sheet material."""
    if isinstance(node, SheetBodyIR):
        return True
    if isinstance(node, (HoleIR, PlasticFeatureIR)):
        return _is_sheet_history(node.target)
    if isinstance(node, (ChamferIR, FilletIR, ShellIR)):
        return _is_sheet_history(node.base)
    if isinstance(node, (RectangularPatternIR, CircularPatternIR)):
        return _is_sheet_history(node.base)
    if isinstance(node, BooleanIR) and isinstance(node.target, BodyIR):
        return _is_sheet_history(node.target)
    return False


def _portable_sheet(shape: Shape) -> SheetBodyIR | None:
    base = _portable_sheet_base(shape)
    if base is not None:
        return base

    if isinstance(shape, SheetContourFlangeShape):
        contour = shape.contour
        distance = shape.distance
        thickness = shape.thickness
        bend_radius = shape.bend_radius
        k_factor = shape.k_factor
        rule_name = shape.rule_name
        flip = shape.flip
        reverse = shape.reverse
    elif _legacy_shape_kind(shape, "sheet_contour_flange"):
        (
            contour, distance, thickness, bend_radius, k_factor,
            rule_name, flip, reverse,
        ) = shape.data
    else:
        contour = None

    if contour is not None:
        chain = _sketch_chain_ir(contour, closed=False)
        rule = _sheet_rule_ir(rule_name, thickness, bend_radius, k_factor)
        if chain is None or rule is None:
            return None
        try:
            return SheetContourFlangeIR(
                contour=chain,
                distance=distance,
                rule=rule,
                flip=flip,
                reverse=reverse,
            )
        except ValueError:
            return None

    typed_history = isinstance(
        shape,
        (
            SheetFoldShape,
            SheetEdgeFlangeShape,
            SheetHemShape,
            SheetPathFlangeShape,
            SheetPerforateShape,
        ),
    )
    if typed_history:
        original = shape.source
    elif _legacy_shape_kind(
        shape,
        "sheet_fold",
        "sheet_edge_flange",
        "sheet_hem",
        "sheet_path_flange",
        "sheet_perforate",
    ):
        original = shape.data[0]
    else:
        return None

    typed_base = _portable_sheet(original)
    if typed_base is None:
        normalized = _normalize_node(original)
        if not isinstance(normalized, BodyIR) or not _is_sheet_history(normalized):
            return None
        typed_base = normalized

    try:
        if isinstance(shape, SheetFoldShape):
            line = shape.line
            angle = shape.angle
            fixed = shape.fixed
            position = shape.position
            flip = shape.flip
        elif _legacy_shape_kind(shape, "sheet_fold"):
            _original, line, angle, fixed, position, flip = shape.data
        else:
            line = None
        if line is not None:
            if isinstance(line, Shape):
                semantic_line = _sketch_chain_ir(line, closed=False)
                if semantic_line is None:
                    return None
            else:
                semantic_line = tuple(tuple(float(v) for v in point) for point in line)
            return SheetFoldIR(
                base=typed_base,
                line=semantic_line,
                angle=angle,
                fixed=None if fixed is None else tuple(float(v) for v in fixed),
                position=position,
                flip=flip,
            )

        if isinstance(shape, SheetEdgeFlangeShape):
            edges = shape.edges
            height = shape.height
            angle = shape.angle
            height_from = shape.height_from
            position = shape.position
            flip = shape.flip
        elif _legacy_shape_kind(shape, "sheet_edge_flange"):
            (
                _original, edges, height, angle,
                height_from, position, flip,
            ) = shape.data
        else:
            edges = None
        if edges is not None:
            return SheetEdgeFlangeIR(
                base=typed_base,
                edges=tuple(tuple(point) for point in edges),
                height=height,
                angle=angle,
                height_from=height_from,
                position=position,
                flip=flip,
            )

        if isinstance(shape, SheetHemShape):
            edges = shape.edges
            length = shape.length
            gap = shape.gap
            flip = shape.flip
        elif _legacy_shape_kind(shape, "sheet_hem"):
            _original, edges, length, gap, flip = shape.data
        else:
            edges = None
        if edges is not None:
            return SheetHemIR(
                base=typed_base,
                edges=tuple(tuple(point) for point in edges),
                length=length,
                gap=gap,
                flip=flip,
            )

        if isinstance(shape, SheetPathFlangeShape):
            edge = shape.edge
            path = shape.path
            radius = shape.radius
        elif _legacy_shape_kind(shape, "sheet_path_flange"):
            _original, edge, path, radius = shape.data
        else:
            path = None
        if path is not None:
            semantic_path = _sketch_chain_ir(path, closed=False)
            if semantic_path is None:
                return None
            return SheetPathFlangeIR(
                base=typed_base,
                edge=tuple(edge),
                path=semantic_path,
                radius=radius,
            )

        if isinstance(shape, SheetPerforateShape):
            diameter = shape.diameter
            pitch = shape.pitch
            margin = shape.margin
            pattern = shape.pattern
        elif _legacy_shape_kind(shape, "sheet_perforate"):
            _original, diameter, pitch, margin, pattern = shape.data
        else:
            return None
        return SheetPerforateIR(
            base=typed_base,
            diameter=diameter,
            pitch=pitch,
            margin=margin,
            pattern=pattern,
        )
    except (TypeError, ValueError):
        return None

