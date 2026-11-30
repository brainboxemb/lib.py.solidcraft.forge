"""SCPF: readable Python CAD model descriptions compiled to SolidCraft."""

from . import cadmath
from .compiler import ModelError, compile_model
from .frontend.drawings import (
    DrawingDimension,
    DrawingNote,
    DrawingRevision,
    DrawingView,
)
from .frontend.features import (
    Boss,
    CounterboreHole,
    CountersinkHole,
    Hole,
    Lip,
    Rest,
    SnapFit,
    ThreadedHole,
)
from .frontend.model_components import Placement
from .frontend.model_factories import assembly, component
from .frontend.primitives import (
    Box,
    Cone,
    Cylinder,
    OvalTube,
    RectTube,
    Sphere,
    Torus,
    Tube,
)
from .frontend.profiles import (
    Circle2D,
    Ellipse2D,
    Polygon2D,
    Rectangle2D,
    RoundedRectangle2D,
    SlotArcCenter2D,
    SlotArcThreePoint2D,
    SlotCenterPoint2D,
    SlotCenterToCenter2D,
    SlotOverall2D,
)
from .frontend.scalars import (
    Parameter,
    back,
    down,
    front,
    half,
    left,
    midpoint,
    pv,
    right,
    up,
)
from .frontend.selectors import (
    Anchor,
    AnchorFrame,
    AnchorTopology,
    Axis,
    AxisLine,
    BACK,
    BOTTOM,
    CENTER,
    Depth,
    Edges,
    Faces,
    FRONT,
    LEFT,
    RIGHT,
    TOP,
    X,
    Y,
    Z,
)
from .frontend.shape import Shape, feature
from .frontend.sketch import Sketch
from .runner import ModelParameterWarning, run_script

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
