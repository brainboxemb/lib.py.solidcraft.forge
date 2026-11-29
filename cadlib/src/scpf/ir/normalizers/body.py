"""Normalize recursive typed frontend body history into semantic IR.

Inputs: typed frontend body/history objects and already-normalized semantic children.
Outputs: backend-neutral BodyIR trees for supported history.
Lifecycle: Active semantic normalizer; unsupported intent fails closed.
"""
from __future__ import annotations

from ...frontend.history import ExportedFeatureShape
from ...frontend.operations import BooleanShape
from ...frontend.placement import TranslationShape
from ...frontend.scalars import _dim_add
from ...frontend.shape import Shape, _legacy_shape_kind
from ..base import BodyIR, BoxIR, ConeIR, CylinderIR, PlacementIR, SphereIR
from ..body import BooleanIR, IRNode, TranslationIR
from ..operations import ExtrudeIR

def _translation_compatible_body(node: IRNode) -> bool:
    """Return whether current stable body translation supports this typed tree."""
    if isinstance(node, PlacementIR):
        return isinstance(
            node.primitive,
            (BoxIR, CylinderIR, ConeIR, SphereIR),
        )
    if isinstance(node, TranslationIR):
        return _translation_compatible_body(node.body)
    if isinstance(node, ExtrudeIR):
        return (
            node.operation == "new_body"
            and node.target is None
            and node.sketch.support is None
        )
    if isinstance(node, BooleanIR):
        return (
            _translation_compatible_body(node.target)
            and _translation_compatible_body(node.tool)
        )
    return False


def _translation_ir(shape: Shape) -> TranslationIR | None:
    """Normalize qualified geometric body translation into TranslationIR."""
    if isinstance(shape, TranslationShape):
        child, offset = shape.source, shape.offset
    elif _legacy_shape_kind(shape, "translated"):
        child, offset = shape.data
    else:
        return None
    body = _normalize_node(child)
    if not _translation_compatible_body(body):
        return None
    if isinstance(body, TranslationIR):
        offset = tuple(
            _dim_add(body.offset[index], offset[index])
            for index in range(3)
        )
        body = body.body
    try:
        return TranslationIR(
            body=body,
            offset=tuple(offset),
        )
    except (TypeError, ValueError):
        return None


def _normalize_node(shape: Shape) -> IRNode:
    from .features import (
        _portable_anchored_cylinder,
        _portable_hole,
        _portable_pattern,
        _portable_plastic_feature,
        _portable_shell,
    )
    from .operations import (
        _portable_chamfer,
        _portable_fillet,
        _portable_revolve,
        _portable_solid_transform,
        _portable_taper,
    )
    from .placement import _portable_placement
    from .presentation import _portable_presentation
    from .sheet_metal import _portable_sheet
    from .sketch import (
        _portable_attached_extrude,
        _portable_extrude,
        _portable_standalone_sketch,
    )

    if isinstance(shape, ExportedFeatureShape):
        return _normalize_node(shape.source)
    if _legacy_shape_kind(shape, "exported_feature"):
        source, _name = shape.data
        return _normalize_node(source)
    if _legacy_shape_kind(shape, "named_feature"):
        source, _name, _suppressed = shape.data
        return _normalize_node(source)

    presentation = _portable_presentation(shape, _normalize_node)
    if presentation is not None:
        return presentation

    sheet = _portable_sheet(shape)
    if sheet is not None:
        return sheet

    placement = _portable_placement(shape)
    if placement is not None:
        return placement

    translation = _translation_ir(shape)
    if translation is not None:
        return translation

    if isinstance(shape, BooleanShape):
        target_shape, tool_shape = shape.target, shape.tool
        boolean_operation = shape.operation
    elif _legacy_shape_kind(shape, "union", "difference", "intersection"):
        target_shape, tool_shape = shape.data
        boolean_operation = {
            "union": "join",
            "difference": "cut",
            "intersection": "intersect",
        }[shape.kind]
    else:
        boolean_operation = None

    if boolean_operation is not None:
        # Preserve an authored subtractive Revolve as that feature rather than
        # manufacturing a new-body Revolve followed by a generic Boolean.
        if boolean_operation == "cut":
            target_placement = _portable_placement(target_shape)
            if (
                target_placement is not None
                and isinstance(target_placement.primitive, BoxIR)
            ):
                revolve_cut = _portable_revolve(
                    tool_shape,
                    operation="cut",
                    target=target_placement,
                )
                if revolve_cut is not None:
                    return revolve_cut

        target = _normalize_node(target_shape)
        if boolean_operation in {"join", "cut"}:
            anchored_cylinder = _portable_anchored_cylinder(
                target,
                target_shape,
                tool_shape,
                boolean_operation,
            )
            if anchored_cylinder is not None:
                return anchored_cylinder
            attached_extrude = _portable_attached_extrude(
                target,
                target_shape,
                tool_shape,
                boolean_operation,
            )
            if attached_extrude is not None:
                return attached_extrude
            hole = _portable_hole(target, target_shape, tool_shape)
            if hole is not None:
                from ..sheet_metal import SheetBodyIR, SheetFeatureIR
                if isinstance(hole.target, SheetBodyIR):
                    return SheetFeatureIR(feature=hole)
                return hole
        if boolean_operation == "join":
            plastic = _portable_plastic_feature(
                target,
                target_shape,
                tool_shape,
            )
            if plastic is not None:
                return plastic

        tool = _normalize_node(tool_shape)
        if isinstance(target, BodyIR) and isinstance(tool, BodyIR):
            return BooleanIR(
                operation=boolean_operation,
                target=target,
                tool=tool,
            )
        raise ValueError(
            "Boolean "
            f"{boolean_operation} requires typed solid body operands; "
            f"got {type(target).__name__} and {type(tool).__name__}"
        )

    standalone_sketch = _portable_standalone_sketch(shape)
    if standalone_sketch is not None:
        return standalone_sketch

    extrude = _portable_extrude(shape)
    if extrude is not None:
        return extrude

    revolve = _portable_revolve(shape)
    if revolve is not None:
        return revolve

    fillet = _portable_fillet(shape)
    if fillet is not None:
        return fillet

    chamfer = _portable_chamfer(shape)
    if chamfer is not None:
        return chamfer

    taper = _portable_taper(shape)
    if taper is not None:
        return taper

    transform = _portable_solid_transform(shape)
    if transform is not None:
        return transform

    pattern = _portable_pattern(shape)
    if pattern is not None:
        return pattern

    shell = _portable_shell(shape)
    if shell is not None:
        return shell

    raise ValueError(
        "unsupported Forge semantic shape "
        f"{shape.kind!r} ({type(shape).__name__}); "
        "no typed semantic IR normalizer owns this authored intent"
    )
