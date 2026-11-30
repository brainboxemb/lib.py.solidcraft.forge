"""Normalize typed sheet-metal authoring history into semantic IR.

Inputs: sheet-base/continuation frontend objects and normalized body history.
Outputs: backend-neutral sheet-metal semantic nodes with sheet type preserved.
Lifecycle: Active semantic normalizer.
"""
from __future__ import annotations

from ...frontend.shape import Shape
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
    if not isinstance(shape, SheetBaseShape):
        return None

    if (
        shape.plane != "XY"
        or shape.origin is not None
        or shape.plane_offset is not None
        or shape.operations
        or len(shape.profiles) != 1
    ):
        return None

    rule = _sheet_rule_ir(
        shape.rule_name,
        shape.thickness,
        shape.bend_radius,
        shape.k_factor,
    )
    if rule is None:
        return None

    profile, profile_anchor, offset = shape.profiles[0]
    if isinstance(profile, ConnectedProfileShape):
        if profile_anchor is not None:
            return None
        blank = _sketch_chain_ir(
            profile,
            closed=True,
            name=shape.sketch_name,
            plane=shape.plane,
            offset=offset,
        )
    else:
        semantic = _profile_ir_from_shape(
            profile,
            profile_anchor,
            offset,
            shape.plane,
        )
        if semantic is None:
            return None
        blank = SketchIR(
            name=shape.sketch_name,
            plane=PlaneIR("XY"),
            profiles=(semantic,),
        )
    if blank is None:
        return None
    try:
        return SheetBaseIR(blank=blank, rule=rule)
    except ValueError:
        return None


def _portable_sheet(shape: Shape) -> SheetBodyIR | None:
    base = _portable_sheet_base(shape)
    if base is not None:
        return base

    if isinstance(shape, SheetContourFlangeShape):
        chain = _sketch_chain_ir(shape.contour, closed=False)
        rule = _sheet_rule_ir(
            shape.rule_name,
            shape.thickness,
            shape.bend_radius,
            shape.k_factor,
        )
        if chain is None or rule is None:
            return None
        try:
            return SheetContourFlangeIR(
                contour=chain,
                distance=shape.distance,
                rule=rule,
                flip=shape.flip,
                reverse=shape.reverse,
            )
        except ValueError:
            return None

    history_types = (
        SheetFoldShape,
        SheetEdgeFlangeShape,
        SheetHemShape,
        SheetPathFlangeShape,
        SheetPerforateShape,
    )
    if not isinstance(shape, history_types):
        return None

    original = shape.source
    typed_base = _portable_sheet(original)
    if typed_base is None:
        normalized = _normalize_node(original)
        if not isinstance(normalized, SheetBodyIR):
            return None
        typed_base = normalized

    try:
        if isinstance(shape, SheetFoldShape):
            if isinstance(shape.line, Shape):
                semantic_line = _sketch_chain_ir(shape.line, closed=False)
                if semantic_line is None:
                    return None
            else:
                semantic_line = tuple(
                    tuple(float(value) for value in point)
                    for point in shape.line
                )
            return SheetFoldIR(
                base=typed_base,
                line=semantic_line,
                angle=shape.angle,
                fixed=(
                    None
                    if shape.fixed is None
                    else tuple(float(value) for value in shape.fixed)
                ),
                position=shape.position,
                flip=shape.flip,
            )

        if isinstance(shape, SheetEdgeFlangeShape):
            return SheetEdgeFlangeIR(
                base=typed_base,
                edges=tuple(tuple(point) for point in shape.edges),
                height=shape.height,
                angle=shape.angle,
                height_from=shape.height_from,
                position=shape.position,
                flip=shape.flip,
            )

        if isinstance(shape, SheetHemShape):
            return SheetHemIR(
                base=typed_base,
                edges=tuple(tuple(point) for point in shape.edges),
                length=shape.length,
                gap=shape.gap,
                flip=shape.flip,
            )

        if isinstance(shape, SheetPathFlangeShape):
            semantic_path = _sketch_chain_ir(shape.path, closed=False)
            if semantic_path is None:
                return None
            return SheetPathFlangeIR(
                base=typed_base,
                edge=tuple(shape.edge),
                path=semantic_path,
                radius=shape.radius,
            )

        return SheetPerforateIR(
            base=typed_base,
            diameter=shape.diameter,
            pitch=shape.pitch,
            margin=shape.margin,
            pattern=shape.pattern,
        )
    except (TypeError, ValueError):
        return None
