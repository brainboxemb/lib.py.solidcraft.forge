"""Own engine-neutral reusable-component, Assembly and presentation semantic IR.

Inputs: authored reusable definitions/occurrences/relationships plus normalized
component ModelIR and final-design drawing/exploded presentation intent.
Outputs: immutable semantic definitions, occurrences, relationships, anchors,
drawings and exploded views using semantic identity only.
Lifecycle: Active semantic design owner; native component, occurrence, replay and
drawing ids are introduced only during backend lowering.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any

from .frontend.scalars import _pv as pv, parameters_in
from .frontend.selectors import Anchor, AnchorFrame, AnchorTopology
from .frontend.history import ExportedFeatureShape
from .ir import FeatureRefIR, ModelIR, normalize_shape
from .frontend.model_assembly import Assembly, AssemblyAnchor
from .frontend.model_components import (
    Attachment,
    ModelDefinition,
    ModelInstance,
    Placement,
    _rectangular_bounds,
)


@dataclass(frozen=True)
class AnchorFrameIR:
    """One semantic local attachment frame."""

    origin: tuple[Any, Any, Any]
    z: tuple[float, float, float]
    x: tuple[float, float, float]


@dataclass(frozen=True)
class AnchorTopologyIR:
    """One semantic local topology-based attachment reference."""

    edge: tuple[Any, Any, Any]
    on: tuple[Any, Any, Any]
    corner: tuple[Any, Any, Any] | None = None
    z: tuple[float, float, float] | None = None
    x: tuple[float, float, float] | None = None


@dataclass(frozen=True)
class AnchorReferenceIR:
    """Engine-neutral occurrence attachment reference."""

    kind: str
    value: str | AnchorFrameIR | AnchorTopologyIR

    def __post_init__(self):
        if self.kind not in {"standard", "named", "frame", "topology"}:
            raise ValueError("AnchorReferenceIR kind is unsupported")
        if self.kind in {"standard", "named"}:
            if not isinstance(self.value, str) or not self.value:
                raise ValueError("named AnchorReferenceIR requires non-empty text")
        elif self.kind == "frame" and not isinstance(self.value, AnchorFrameIR):
            raise ValueError("frame AnchorReferenceIR requires AnchorFrameIR")
        elif self.kind == "topology" and not isinstance(
            self.value, AnchorTopologyIR
        ):
            raise ValueError(
                "topology AnchorReferenceIR requires AnchorTopologyIR"
            )


@dataclass(frozen=True)
class OccurrencePlacementIR:
    """Absolute semantic pose in the parent assembly coordinate frame."""

    position: tuple[Any, Any, Any]
    rotation_axis: tuple[float, float, float] | None = None
    rotation_angle: float | None = None

    def __post_init__(self):
        if (
            not isinstance(self.position, tuple)
            or len(self.position) != 3
            or any(
                isinstance(value, bool) or not isfinite(pv(value))
                for value in self.position
            )
        ):
            raise ValueError(
                "OccurrencePlacementIR position must contain finite CAD dimensions"
            )
        if (self.rotation_axis is None) != (self.rotation_angle is None):
            raise ValueError(
                "OccurrencePlacementIR rotation axis/angle must be supplied together"
            )
        if self.rotation_axis is not None:
            if (
                len(self.rotation_axis) != 3
                or any(not isfinite(value) for value in self.rotation_axis)
                or sum(value * value for value in self.rotation_axis) <= 0
                or not isfinite(self.rotation_angle)
            ):
                raise ValueError(
                    "OccurrencePlacementIR rotation must be finite and non-zero-axis"
                )


@dataclass(frozen=True)
class ComponentDefinitionIR:
    """Reusable physical component definition independent of native identity."""

    id: str
    class_name: str
    model: ModelIR
    parameters: tuple[tuple[str, float], ...]
    fixed_inputs: tuple[tuple[str, object], ...]
    external_parameters: tuple[tuple[str, float], ...]
    input_bindings: tuple[tuple[str, str], ...]
    anchors: tuple[tuple[str, AnchorFrameIR | AnchorTopologyIR], ...]
    exported_features: tuple[str, ...]
    exported_feature_refs: tuple[tuple[str, FeatureRefIR], ...] = ()
    bounds: tuple[
        tuple[Any, Any],
        tuple[Any, Any],
        tuple[Any, Any],
    ] | None = None

    def __post_init__(self):
        if not self.id.startswith("definition_"):
            raise ValueError("ComponentDefinitionIR id must be semantic")
        if not isinstance(self.model, ModelIR):
            raise ValueError("ComponentDefinitionIR model must be ModelIR")
        if len(set(self.exported_features)) != len(self.exported_features):
            raise ValueError("component exported feature names must be unique")
        ref_names = tuple(name for name, _reference in self.exported_feature_refs)
        if len(set(ref_names)) != len(ref_names):
            raise ValueError("component exported feature references must be unique")
        if any(name not in self.exported_features for name in ref_names):
            raise ValueError(
                "component exported feature reference requires exported feature name"
            )
        if any(
            not isinstance(reference, FeatureRefIR)
            for _name, reference in self.exported_feature_refs
        ):
            raise ValueError(
                "component exported feature references must use FeatureRefIR"
            )
        if self.exported_feature_refs:
            from .ir import resolve_feature_ref
            for _name, reference in self.exported_feature_refs:
                resolve_feature_ref(self.model.root, reference)


@dataclass(frozen=True)
class ComponentFeatureRefIR:
    """Definition-level reference to one explicitly exported child feature."""

    definition: str
    name: str

    def __post_init__(self):
        if not self.definition.startswith("definition_"):
            raise ValueError("ComponentFeatureRefIR definition must be semantic id")
        if (
            not isinstance(self.name, str)
            or not self.name.isidentifier()
            or self.name.startswith("_")
        ):
            raise ValueError("ComponentFeatureRefIR name must be public identity")


@dataclass(frozen=True)
class OccurrenceIR:
    """One semantic occurrence of a reusable definition."""

    id: str
    definition: str
    placement: OccurrencePlacementIR
    name: str | None = None
    group: str | None = None
    flattened_parameters: tuple[str, ...] = ()

    def __post_init__(self):
        if not self.id.startswith("occurrence_"):
            raise ValueError("OccurrenceIR id must be semantic")
        if not self.definition.startswith("definition_"):
            raise ValueError("OccurrenceIR definition must be semantic id")
        if not isinstance(self.placement, OccurrencePlacementIR):
            raise ValueError("OccurrenceIR placement must be OccurrencePlacementIR")


@dataclass(frozen=True)
class RelationshipIR:
    """One semantic relationship between two occurrences."""

    child: str
    parent: str
    kind: str
    parent_anchor: AnchorReferenceIR | None
    child_anchor: AnchorReferenceIR | None
    offset: tuple[Any, Any] = (0, 0)
    gap: Any = 0
    angle: float | None = None
    value: float | None = None
    limits: tuple[float, float] | None = None
    flip: bool = False
    name: str | None = None
    as_built: bool = False

    def __post_init__(self):
        if not self.child.startswith("occurrence_") or not self.parent.startswith(
            "occurrence_"
        ):
            raise ValueError("RelationshipIR occurrence references must be semantic")
        if self.kind not in {"rigid", "planar", "revolute"}:
            raise ValueError("RelationshipIR kind is unsupported")
        if self.as_built:
            if (
                self.kind != "rigid"
                or self.parent_anchor is not None
                or self.child_anchor is not None
            ):
                raise ValueError(
                    "as-built RelationshipIR is rigid and has no anchor references"
                )
        elif self.parent_anchor is None or self.child_anchor is None:
            raise ValueError("normal RelationshipIR requires both anchor references")
        if self.kind == "revolute":
            if self.value is None or not isfinite(self.value):
                raise ValueError("revolute RelationshipIR requires finite value")
            if self.limits is not None:
                low, high = self.limits
                if not all(isfinite(v) for v in (low, high)) or low > high:
                    raise ValueError("revolute RelationshipIR limits are invalid")
        elif self.value is not None or self.limits is not None or self.flip:
            raise ValueError(
                "RelationshipIR value/limits/flip require revolute kind"
            )


@dataclass(frozen=True)
class AssemblyAnchorIR:
    """Named assembly-owned datum pointing at one semantic occurrence."""

    name: str
    target: str
    reference: AnchorReferenceIR
    offset: tuple[Any, Any] = (0, 0)


@dataclass(frozen=True)
class DrawingViewIR:
    """Backend-neutral paper placement/display intent for one standard view."""

    at: tuple[float, float] | None = None
    scale: str | None = None
    visual_style: str | None = None

    def __post_init__(self):
        if self.at is not None and (
            not isinstance(self.at, tuple)
            or len(self.at) != 2
            or any(not isfinite(float(value)) for value in self.at)
        ):
            raise ValueError("DrawingViewIR at must be finite paper XY")
        if self.scale is not None and (
            not isinstance(self.scale, str) or not self.scale.strip()
        ):
            raise ValueError("DrawingViewIR scale must be non-empty text")
        if self.visual_style not in {None, "shaded"}:
            raise ValueError("DrawingViewIR visual_style is unsupported")


@dataclass(frozen=True)
class DrawingNoteIR:
    """Backend-neutral technical drawing note."""

    content: str
    at: tuple[float, float]
    cap_mm: float = 3.5
    align: str = "left"

    def __post_init__(self):
        if not isinstance(self.content, str) or not self.content.strip():
            raise ValueError("DrawingNoteIR content must be non-empty")
        if (
            not isinstance(self.at, tuple)
            or len(self.at) != 2
            or any(not isfinite(float(value)) for value in self.at)
        ):
            raise ValueError("DrawingNoteIR at must be finite paper XY")
        if not isfinite(float(self.cap_mm)) or not 0.5 <= float(self.cap_mm) <= 100:
            raise ValueError("DrawingNoteIR cap_mm is outside qualified range")
        if self.align not in {"left", "centre", "right"}:
            raise ValueError("DrawingNoteIR align is unsupported")


@dataclass(frozen=True)
class DrawingRevisionIR:
    """Backend-neutral drawing revision row."""

    revision: str | None = None
    description: str | None = None
    designer: str | None = None
    checker: str | None = None
    date: str | None = None
    hidden: bool = False

    def __post_init__(self):
        values = (
            self.revision,
            self.description,
            self.designer,
            self.checker,
            self.date,
        )
        if not any(value is not None for value in values):
            raise ValueError("DrawingRevisionIR requires one text field")
        if any(
            value is not None
            and (not isinstance(value, str) or not value.strip())
            for value in values
        ):
            raise ValueError("DrawingRevisionIR text fields must be non-empty")
        if not isinstance(self.hidden, bool):
            raise ValueError("DrawingRevisionIR hidden must be bool")


@dataclass(frozen=True)
class DrawingDimensionIR:
    """Backend-neutral model-space drawing dimension intent."""

    view: str
    kind: str
    a: tuple[float, float, float] | None = None
    b: tuple[float, float, float] | None = None
    edge: tuple[float, float, float] | None = None
    direction: str = "aligned"
    diameter: bool | None = None
    offset_mm: float = 10.0
    override_text: str | None = None
    decimals: int = 2
    line_through_mm: tuple[float, float] | None = None

    def __post_init__(self):
        if self.view not in {"front", "top", "right", "iso"}:
            raise ValueError("DrawingDimensionIR view is unsupported")
        if self.kind not in {"linear", "faces", "radial"}:
            raise ValueError("DrawingDimensionIR kind is unsupported")

        def finite_point(value, size):
            return (
                isinstance(value, tuple)
                and len(value) == size
                and all(isfinite(float(item)) for item in value)
            )

        if self.kind in {"linear", "faces"}:
            if (
                not finite_point(self.a, 3)
                or not finite_point(self.b, 3)
                or self.edge is not None
            ):
                raise ValueError(
                    "linear/faces DrawingDimensionIR requires finite a/b"
                )
            if self.direction not in {"aligned", "horizontal", "vertical"}:
                raise ValueError("DrawingDimensionIR direction is unsupported")
            if self.diameter is not None:
                raise ValueError(
                    "linear/faces DrawingDimensionIR cannot set diameter"
                )
        else:
            if (
                not finite_point(self.edge, 3)
                or self.a is not None
                or self.b is not None
            ):
                raise ValueError(
                    "radial DrawingDimensionIR requires one finite edge pick"
                )
            if self.diameter is not None and not isinstance(self.diameter, bool):
                raise ValueError("DrawingDimensionIR diameter must be bool or None")

        if not isfinite(float(self.offset_mm)):
            raise ValueError("DrawingDimensionIR offset_mm must be finite")
        if (
            isinstance(self.decimals, bool)
            or not isinstance(self.decimals, int)
            or not 0 <= self.decimals <= 6
        ):
            raise ValueError("DrawingDimensionIR decimals must be 0..6")
        if self.override_text is not None and (
            not isinstance(self.override_text, str)
            or not self.override_text.strip()
        ):
            raise ValueError(
                "DrawingDimensionIR override_text must be non-empty text"
            )
        if (
            self.line_through_mm is not None
            and not finite_point(self.line_through_mm, 2)
        ):
            raise ValueError(
                "DrawingDimensionIR line_through_mm must be finite paper XY"
            )


@dataclass(frozen=True)
class ComponentDrawingIR:
    """One final-design drawing referencing semantic assembly occurrence identity."""

    name: str
    target: str
    template: str
    sheet_name: str
    pdf_path: str
    scale: str | None = None
    gap_mm: float = 20.0
    views: tuple[tuple[str, DrawingViewIR], ...] = ()
    properties: tuple[tuple[str, str], ...] = ()
    title_block: tuple[tuple[str, str | None], ...] = ()
    title_block_style: str | None = None
    revision: DrawingRevisionIR | None = None
    notes: tuple[DrawingNoteIR, ...] = ()
    dimensions: tuple[DrawingDimensionIR, ...] = ()

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("ComponentDrawingIR name must be non-empty")
        if not isinstance(self.template, str) or not self.template:
            raise ValueError("ComponentDrawingIR template must be non-empty")
        if not isinstance(self.sheet_name, str) or not self.sheet_name:
            raise ValueError("ComponentDrawingIR sheet_name must be non-empty")
        if not isinstance(self.pdf_path, str) or not self.pdf_path:
            raise ValueError("ComponentDrawingIR pdf_path must be non-empty")
        if not isfinite(float(self.gap_mm)):
            raise ValueError("ComponentDrawingIR gap_mm must be finite")
        if self.scale is not None and (
            not isinstance(self.scale, str) or not self.scale.strip()
        ):
            raise ValueError("ComponentDrawingIR scale must be non-empty text")
        if self.title_block_style not in {None, "built-in", "compact"}:
            raise ValueError("ComponentDrawingIR title_block_style is unsupported")
        if not self.target.startswith("occurrence_"):
            raise ValueError("ComponentDrawingIR target must be semantic occurrence id")
        if any(
            name not in {"front", "top", "right", "iso"}
            or not isinstance(view, DrawingViewIR)
            for name, view in self.views
        ):
            raise ValueError("ComponentDrawingIR views are invalid")
        if any(not isinstance(note, DrawingNoteIR) for note in self.notes):
            raise ValueError("ComponentDrawingIR notes must use DrawingNoteIR")
        if any(
            not isinstance(dimension, DrawingDimensionIR)
            for dimension in self.dimensions
        ):
            raise ValueError(
                "ComponentDrawingIR dimensions must use DrawingDimensionIR"
            )
        if self.revision is not None and not isinstance(
            self.revision,
            DrawingRevisionIR,
        ):
            raise ValueError(
                "ComponentDrawingIR revision must use DrawingRevisionIR"
            )


@dataclass(frozen=True)
class ExplodedMoveIR:
    """One presentation-only translation of a semantic occurrence."""

    occurrence: str
    translation: tuple[float, float, float]

    def __post_init__(self):
        if not self.occurrence.startswith("occurrence_"):
            raise ValueError("ExplodedMoveIR occurrence must be semantic id")
        if (
            not isinstance(self.translation, tuple)
            or len(self.translation) != 3
            or any(not isfinite(float(value)) for value in self.translation)
        ):
            raise ValueError("ExplodedMoveIR translation must be finite XYZ")
        if not any(float(value) != 0 for value in self.translation):
            raise ValueError("ExplodedMoveIR translation must be non-zero")


@dataclass(frozen=True)
class ExplodedViewIR:
    """One persistent exploded-presentation definition."""

    name: str
    scale: float | None = None
    moves: tuple[ExplodedMoveIR, ...] = ()

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("ExplodedViewIR name must be non-empty")
        if self.scale is not None and (
            not isfinite(float(self.scale)) or float(self.scale) <= 0
        ):
            raise ValueError("ExplodedViewIR scale must be positive finite")
        if self.scale is not None and self.moves:
            raise ValueError("ExplodedViewIR uses either scale or explicit moves")
        if any(not isinstance(move, ExplodedMoveIR) for move in self.moves):
            raise ValueError("ExplodedViewIR moves must use ExplodedMoveIR")


@dataclass(frozen=True)
class AssemblyIR:
    """Reusable assembly geometry plus final-design presentation intent."""

    definitions: tuple[ComponentDefinitionIR, ...]
    occurrences: tuple[OccurrenceIR, ...]
    relationships: tuple[RelationshipIR, ...] = ()
    anchors: tuple[AssemblyAnchorIR, ...] = ()
    drawings: tuple[ComponentDrawingIR, ...] = ()
    exploded_views: tuple[ExplodedViewIR, ...] = ()
    exploded_display: str | None = None
    exploded_display_set: bool = False

    def __post_init__(self):
        definition_ids = {item.id for item in self.definitions}
        occurrence_ids = {item.id for item in self.occurrences}
        if len(definition_ids) != len(self.definitions):
            raise ValueError("AssemblyIR definition ids must be unique")
        if len(occurrence_ids) != len(self.occurrences):
            raise ValueError("AssemblyIR occurrence ids must be unique")
        if not self.occurrences:
            raise ValueError("AssemblyIR requires at least one occurrence")
        if any(item.definition not in definition_ids for item in self.occurrences):
            raise ValueError("AssemblyIR occurrence references missing definition")
        if any(
            item.child not in occurrence_ids or item.parent not in occurrence_ids
            for item in self.relationships
        ):
            raise ValueError("AssemblyIR relationship references missing occurrence")
        if any(item.target not in occurrence_ids for item in self.anchors):
            raise ValueError("AssemblyIR anchor references missing occurrence")
        if (
            not isinstance(self.drawings, tuple)
            or any(not isinstance(item, ComponentDrawingIR) for item in self.drawings)
        ):
            raise ValueError("AssemblyIR drawings must use ComponentDrawingIR")
        if (
            not isinstance(self.exploded_views, tuple)
            or any(not isinstance(item, ExplodedViewIR) for item in self.exploded_views)
        ):
            raise ValueError("AssemblyIR exploded_views must use ExplodedViewIR")
        if not isinstance(self.exploded_display_set, bool):
            raise ValueError("AssemblyIR exploded_display_set must be bool")
        if not self.exploded_display_set and self.exploded_display is not None:
            raise ValueError("AssemblyIR exploded display requires explicit display state")
        if any(item.target not in occurrence_ids for item in self.drawings):
            raise ValueError("AssemblyIR drawing references missing occurrence")
        if any(
            move.occurrence not in occurrence_ids
            for view in self.exploded_views
            for move in view.moves
        ):
            raise ValueError("AssemblyIR exploded view references missing occurrence")
        view_names = {view.name for view in self.exploded_views}
        if len(view_names) != len(self.exploded_views):
            raise ValueError("AssemblyIR exploded view names must be unique")
        if (
            self.exploded_display_set
            and self.exploded_display is not None
            and self.exploded_display not in view_names
        ):
            raise ValueError("AssemblyIR exploded display references missing view")


def component_feature_ref(
    model: AssemblyIR,
    occurrence: str,
    name: str,
) -> ComponentFeatureRefIR:
    """Resolve occurrence-facing exported feature API to definition identity."""
    if not isinstance(model, AssemblyIR):
        raise TypeError("component feature resolution requires AssemblyIR")
    try:
        occurrence_ir = next(
            item for item in model.occurrences if item.id == occurrence
        )
    except StopIteration as exc:
        raise ValueError(
            f"AssemblyIR has no occurrence {occurrence!r}"
        ) from exc
    definition = next(
        item for item in model.definitions
        if item.id == occurrence_ir.definition
    )
    if name not in definition.exported_features:
        raise ValueError(
            f"component definition has no exported feature {name!r}"
        )
    return ComponentFeatureRefIR(
        definition=definition.id,
        name=name,
    )


def normalize_assembly(value: ModelInstance | Assembly) -> AssemblyIR:
    """Normalize one authored reusable-component assembly into semantic IR."""
    assembly = Assembly((value,)) if isinstance(value, ModelInstance) else value
    if not isinstance(assembly, Assembly):
        raise TypeError("assembly normalization requires ModelInstance or Assembly")
    if not assembly.instances:
        raise ValueError("assembly normalization requires at least one occurrence")

    definition_ids = {}
    definitions = []
    occurrence_ids = {
        instance.occurrence_id: f"occurrence_{index}"
        for index, instance in enumerate(assembly.instances, start=1)
    }

    for instance in assembly.instances:
        key = instance.definition.key
        if key in definition_ids:
            continue
        definition_id = f"definition_{len(definition_ids) + 1}"
        definition_ids[key] = definition_id
        definition = instance.definition
        model = normalize_shape(definition.shape)
        from .ir.normalizers.configuration import _configuration_feature_ref
        exported_feature_refs = tuple(
            (
                name,
                _configuration_feature_ref(
                    definition.shape,
                    (
                        feature.source
                        if isinstance(feature, ExportedFeatureShape)
                        else feature
                    ),
                    model.root,
                ),
            )
            for name, feature in definition.features
        )
        definitions.append(
            ComponentDefinitionIR(
                id=definition_id,
                class_name=definition.class_name,
                model=model,
                parameters=definition.parameters,
                fixed_inputs=definition.fixed_inputs,
                external_parameters=definition.external_parameters,
                input_bindings=definition.input_bindings,
                anchors=tuple(
                    (
                        name,
                        _frame_ir(anchor)
                        if isinstance(anchor, AnchorFrame)
                        else _topology_ir(anchor),
                    )
                    for name, anchor in definition.anchors
                ),
                exported_features=tuple(name for name, _ in definition.features),
                exported_feature_refs=exported_feature_refs,
                bounds=_definition_bounds(instance),
            )
        )

    occurrences = tuple(
        OccurrenceIR(
            id=occurrence_ids[instance.occurrence_id],
            definition=definition_ids[instance.definition.key],
            placement=_placement_ir(instance.placement),
            name=instance.name,
            group=instance.group_name,
            flattened_parameters=instance.flattened_parameters,
        )
        for instance in assembly.instances
    )

    relationships = []
    for instance in assembly.instances:
        attachment = instance.attachment
        if attachment is None:
            continue
        child = occurrence_ids[instance.occurrence_id]
        try:
            parent = occurrence_ids[attachment.target.occurrence_id]
        except KeyError as exc:
            raise ValueError(
                "attachment target must belong to normalized Assembly"
            ) from exc
        if attachment.as_built:
            relationships.append(
                RelationshipIR(
                    child=child,
                    parent=parent,
                    kind="rigid",
                    parent_anchor=None,
                    child_anchor=None,
                    as_built=True,
                )
            )
            continue

        has_planar_offset = (
            any(pv(value) != 0 for value in attachment.offset)
            or bool(parameters_in(*attachment.offset))
        )
        kind = (
            attachment.kind
            if attachment.kind is not None
            else "planar" if has_planar_offset else "rigid"
        )
        relationships.append(
            RelationshipIR(
                child=child,
                parent=parent,
                kind=kind,
                parent_anchor=_anchor_reference_ir(attachment.parent),
                child_anchor=_anchor_reference_ir(attachment.child),
                offset=tuple(attachment.offset),
                gap=attachment.gap,
                angle=attachment.angle,
                value=attachment.value,
                limits=attachment.limits,
                flip=attachment.flip,
                name=attachment.name,
            )
        )

    anchors = tuple(
        AssemblyAnchorIR(
            name=name,
            target=occurrence_ids[anchor.target.occurrence_id],
            reference=_anchor_reference_ir(anchor.reference),
            offset=tuple(anchor.offset),
        )
        for name, anchor in assembly.anchors
    )

    drawings = tuple(
        _component_drawing_ir(drawing, occurrence_ids)
        for drawing in assembly.drawings
    )
    exploded_views = tuple(
        ExplodedViewIR(
            name=view.name,
            scale=view.scale,
            moves=tuple(
                ExplodedMoveIR(
                    occurrence=occurrence_ids[occurrence_id],
                    translation=tuple(translation),
                )
                for occurrence_id, translation in view.moves
            ),
        )
        for view in assembly.exploded_views
    )

    return AssemblyIR(
        definitions=tuple(definitions),
        occurrences=occurrences,
        relationships=tuple(relationships),
        anchors=anchors,
        drawings=drawings,
        exploded_views=exploded_views,
        exploded_display=assembly.exploded_display,
        exploded_display_set=assembly.exploded_display_set,
    )


def _frame_ir(value: AnchorFrame) -> AnchorFrameIR:
    return AnchorFrameIR(
        origin=tuple(value.origin),
        z=tuple(float(v) for v in value.z),
        x=tuple(float(v) for v in value.x),
    )


def _topology_ir(value: AnchorTopology) -> AnchorTopologyIR:
    return AnchorTopologyIR(
        edge=tuple(value.edge),
        on=tuple(value.on),
        corner=None if value.corner is None else tuple(value.corner),
        z=None if value.z is None else tuple(float(v) for v in value.z),
        x=None if value.x is None else tuple(float(v) for v in value.x),
    )


def _anchor_reference_ir(value) -> AnchorReferenceIR:
    if isinstance(value, Anchor):
        return AnchorReferenceIR("standard", value.value)
    if isinstance(value, str):
        return AnchorReferenceIR("named", value)
    if isinstance(value, AnchorFrame):
        return AnchorReferenceIR("frame", _frame_ir(value))
    if isinstance(value, AnchorTopology):
        return AnchorReferenceIR("topology", _topology_ir(value))
    raise TypeError("assembly anchor reference is outside semantic IR")


def _placement_ir(value: Placement) -> OccurrencePlacementIR:
    if value.rotation is None:
        return OccurrencePlacementIR(tuple(value.position))
    axis, angle = value.rotation
    return OccurrencePlacementIR(
        tuple(value.position),
        rotation_axis=tuple(float(v) for v in axis),
        rotation_angle=float(angle),
    )


def _definition_bounds(instance: ModelInstance):
    try:
        return tuple(tuple(pair) for pair in _rectangular_bounds(instance))
    except ValueError:
        return None


def _drawing_view_ir(value) -> DrawingViewIR:
    return DrawingViewIR(
        at=None if value.at is None else tuple(value.at),
        scale=value.scale,
        visual_style=value.visual_style,
    )


def _drawing_note_ir(value) -> DrawingNoteIR:
    return DrawingNoteIR(
        content=value.content,
        at=tuple(value.at),
        cap_mm=value.cap_mm,
        align=value.align,
    )


def _drawing_revision_ir(value) -> DrawingRevisionIR:
    return DrawingRevisionIR(
        revision=value.revision,
        description=value.description,
        designer=value.designer,
        checker=value.checker,
        date=value.date,
        hidden=value.hidden,
    )


def _drawing_dimension_ir(value) -> DrawingDimensionIR:
    return DrawingDimensionIR(
        view=value.view,
        kind=value.kind,
        a=None if value.a is None else tuple(value.a),
        b=None if value.b is None else tuple(value.b),
        edge=None if value.edge is None else tuple(value.edge),
        direction=value.direction,
        diameter=value.diameter,
        offset_mm=value.offset_mm,
        override_text=value.override_text,
        decimals=value.decimals,
        line_through_mm=(
            None
            if value.line_through_mm is None
            else tuple(value.line_through_mm)
        ),
    )


def _component_drawing_ir(value, occurrence_ids) -> ComponentDrawingIR:
    try:
        target = occurrence_ids[value.target_occurrence_id]
    except KeyError as exc:
        raise ValueError(
            "drawing target must belong to normalized Assembly"
        ) from exc
    return ComponentDrawingIR(
        name=value.name,
        target=target,
        template=value.template,
        sheet_name=value.sheet_name,
        pdf_path=value.pdf_path,
        scale=value.scale,
        gap_mm=value.gap_mm,
        views=tuple(
            (name, _drawing_view_ir(view))
            for name, view in value.views
        ),
        properties=tuple(value.properties),
        title_block=tuple(value.title_block),
        title_block_style=value.title_block_style,
        revision=(
            None
            if value.revision is None
            else _drawing_revision_ir(value.revision)
        ),
        notes=tuple(_drawing_note_ir(note) for note in value.notes),
        dimensions=tuple(
            _drawing_dimension_ir(dimension)
            for dimension in value.dimensions
        ),
    )


__all__ = [
    "AnchorFrameIR",
    "AnchorTopologyIR",
    "AnchorReferenceIR",
    "OccurrencePlacementIR",
    "ComponentDefinitionIR",
    "ComponentFeatureRefIR",
    "OccurrenceIR",
    "RelationshipIR",
    "AssemblyAnchorIR",
    "DrawingViewIR",
    "DrawingNoteIR",
    "DrawingRevisionIR",
    "DrawingDimensionIR",
    "ComponentDrawingIR",
    "ExplodedMoveIR",
    "ExplodedViewIR",
    "AssemblyIR",
    "component_feature_ref",
    "normalize_assembly",
]
