"""Provide compatibility imports for reusable-model frontend authoring objects.

Inputs: canonical model/assembly classes from scpf.frontend owner modules.
Outputs: stable historical scpf.model_objects names resolving to the same objects.
Lifecycle: Compatibility facade; implementation ownership remains under scpf.frontend.
"""

from .frontend.model_components import (
    Attachment,
    ModelDefinition,
    ModelInstance,
    Placement,
    _ComponentFeatureReference,
    _CORNER_ANCHORS,
    _anchor_local_point,
    _anchor_origin,
    _anchor_point,
    _corner_native_x,
    _corner_normal,
    _corner_origin_points,
    _custom_anchor,
    _face_offset,
    _next_occurrence_id,
    _normalize_rotation,
    _rectangular_bounds,
    _resolve_anchor_reference,
    _unwrap_rectangular_shape,
    _xz_polygon_rectangle_bounds,
)
from .frontend.drawings import (
    ComponentDrawing,
    DrawingDimension,
    DrawingNote,
    DrawingRevision,
    DrawingView,
    _drawing_xy,
    _drawing_xyz,
)
from .frontend.model_assembly import (
    Assembly,
    AssemblyAnchor,
    ExplodedView,
)

__all__ = [
    "ModelDefinition",
    "Attachment",
    "Placement",
    "ModelInstance",
    "AssemblyAnchor",
    "DrawingView",
    "DrawingNote",
    "DrawingRevision",
    "DrawingDimension",
    "ComponentDrawing",
    "ExplodedView",
    "Assembly",
]
