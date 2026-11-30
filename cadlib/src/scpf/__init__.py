"""SCPF: readable Python CAD model descriptions compiled to SolidCraft."""
from .core import (
    Box, Cylinder, Cone, Sphere, Torus, Tube, RectTube, OvalTube, Hole, CounterboreHole, CountersinkHole, ThreadedHole, Lip, SnapFit, Boss, Rest, Depth,
    Rectangle2D, Ellipse2D, RoundedRectangle2D, Circle2D, Polygon2D,
    SlotCenterToCenter2D, SlotOverall2D, SlotCenterPoint2D,
    SlotArcThreePoint2D, SlotArcCenter2D,
    Shape, Parameter, feature, Edges, Faces, Anchor, AnchorFrame, AnchorTopology, Axis, AxisLine, X, Y, Z, CENTER, TOP, BOTTOM, LEFT, RIGHT, FRONT, BACK, up, down, left, right, front, back, half, midpoint, pv,
)
from .compiler import compile_model, ModelError
from . import cadmath
from .frontend.sketch import Sketch
from .runner import run_script, ModelParameterWarning
from .frontend.model_factories import component, assembly
from .model_objects import (
    DrawingDimension,
    DrawingNote,
    DrawingRevision,
    DrawingView,
    Placement,
)

__all__ = [
    "Box", "Cylinder", "Cone", "Sphere", "Torus", "Tube", "RectTube", "OvalTube", "Hole", "CounterboreHole", "CountersinkHole", "ThreadedHole", "Lip", "SnapFit", "Boss", "Rest",
    "Depth", "Rectangle2D", "Ellipse2D", "RoundedRectangle2D", "Circle2D", "Polygon2D",
    "SlotCenterToCenter2D", "SlotOverall2D", "SlotCenterPoint2D",
    "SlotArcThreePoint2D", "SlotArcCenter2D", "Shape", "Parameter", "feature",
    "Edges", "Faces", "Anchor", "AnchorFrame", "AnchorTopology", "Axis", "AxisLine", "X", "Y", "Z", "CENTER", "TOP", "BOTTOM", "LEFT", "RIGHT", "FRONT", "BACK", "up", "down", "left", "right", "front", "back", "half", "midpoint", "pv",
    "Sketch", "Placement", "DrawingView", "DrawingNote", "DrawingRevision",
    "DrawingDimension", "compile_model", "run_script", "component", "assembly",
    "ModelParameterWarning", "ModelError", "cadmath",
]
