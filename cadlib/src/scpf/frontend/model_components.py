"""Own reusable component definitions, occurrences and typed component bounds.

Inputs: authored model classes, placements, anchors, parameters and attachment intent.
Outputs: reusable definitions, ModelInstance values and occurrence relationships.
Lifecycle: Active frontend owner; scpf.model_objects is only a compatibility facade.
"""
from dataclasses import dataclass, field, replace
import re
from itertools import count
from math import isfinite

from ..core import (
    Anchor,
    AnchorFrame,
    AnchorTopology,
    Axis,
    Shape,
    _DirectionSelector,
    _selector_anchor,
    _dim_add,
    _dim_sub,
    half,
    midpoint,
    parameters_in,
    _pv as pv,
)

from .modifiers import ChamferShape, FilletShape, ShellShape
from .operations import BooleanShape, TaperedBoxShape
from .patterns import CircularPatternShape, RectangularPatternShape
from .placement import PlacedBoxShape
from .presentation import AppearanceAssignmentShape, MaterialAssignmentShape
from .primitives import BoxPrimitive
from .profiles import PolygonProfileShape, RectangleProfileShape
from .sketch import StandaloneSketchExtrusionShape


_OCCURRENCE_IDS = count(1)


def _next_occurrence_id():
    """Return one process-local id for a Forge occurrence."""
    return next(_OCCURRENCE_IDS)



@dataclass(frozen=True)
class ModelDefinition:
    """One reusable user-model definition before SolidCraft lowering."""

    class_name: str
    parameters: tuple[tuple[str, float], ...]
    shape: Shape
    fixed_inputs: tuple[tuple[str, object], ...] = ()
    external_parameters: tuple[tuple[str, float], ...] = ()
    input_bindings: tuple[tuple[str, str], ...] = ()
    anchors: tuple[tuple[str, AnchorFrame | AnchorTopology], ...] = ()
    features: tuple[tuple[str, Shape], ...] = ()

    @property
    def key(self):
        return (
            self.class_name,
            self.parameters,
            self.fixed_inputs,
            self.external_parameters,
            self.input_bindings,
            self.anchors,
            tuple(name for name, _ in self.features),
        )


@dataclass(frozen=True)
class Attachment:
    """Associative relationship between two model occurrences."""

    target: "ModelInstance"
    parent: Anchor | str | AnchorFrame | AnchorTopology | None
    child: Anchor | str | AnchorFrame | AnchorTopology | None
    offset: tuple[object, object]
    gap: object = 0
    angle: float | None = None
    kind: str | None = None
    value: float | None = None
    limits: tuple[float, float] | None = None
    flip: bool = False
    name: str | None = None
    as_built: bool = False


@dataclass(frozen=True)
class Placement:
    """Absolute pose of one occurrence in its parent coordinate frame.

    Parameters:
        x: Absolute X position in mm. May be numeric, Parameter or Expression.
        y: Absolute Y position in mm. May be numeric, Parameter or Expression.
        z: Absolute Z position in mm. May be numeric, Parameter or Expression.
        rotation: Optional (axis, degrees) absolute rotation. axis may be X/Y/Z, Axis, or a non-zero XYZ vector.

    Use when:
        Declare the pose of a component occurrence at creation or copy time.

    Limits:
        Placement is occurrence creation state, not a relative move action.
        Coordinates, rotation axis and angle must evaluate to finite values.

    Example:
        Placement(x=160, z=20, rotation=(Axis.Z, 90))
    """

    x: object = 0
    y: object = 0
    z: object = 0
    rotation: tuple[object, object] | None = None

    def __post_init__(self):
        concrete = tuple(pv(value) for value in self.position)
        if not all(isfinite(value) for value in concrete):
            raise ValueError("placement requires finite coordinates")
        if self.rotation is not None:
            if (
                not isinstance(self.rotation, (tuple, list))
                or len(self.rotation) != 2
            ):
                raise ValueError(
                    "placement rotation must be an (axis, degrees) pair"
                )
            axis, degrees = self.rotation
            object.__setattr__(
                self,
                "rotation",
                _normalize_rotation(axis, degrees),
            )

    @property
    def position(self):
        """Return the absolute XYZ coordinates as a tuple."""
        return (self.x, self.y, self.z)

    @property
    def values(self):
        """Return the absolute XYZ coordinates as a tuple."""
        return self.position

    def __iter__(self):
        return iter(self.position)

    def __len__(self):
        return 3

    def __getitem__(self, index):
        return self.position[index]


@dataclass(frozen=True)
class ModelInstance:
    """One placed occurrence of a reusable model definition."""

    definition: ModelDefinition
    placement: Placement = Placement()
    attachment: Attachment | None = None
    group_name: str | None = None
    name: str | None = None
    flattened_parameters: tuple[str, ...] = ()
    _configuration: object | None = field(
        default=None,
        repr=False,
        compare=False,
    )
    _occurrence_id: int = field(
        default_factory=_next_occurrence_id,
        repr=False,
        compare=False,
    )

    def configure(self, *, active, columns, rows, drives=None):
        """Attach rows and optional Parameter drives to this final model."""
        from .configuration import _configure_model
        return _configure_model(
            self,
            active=active,
            columns=columns,
            rows=rows,
            drives=drives,
        )

    @property
    def occurrence_id(self):
        """Internal Forge id for this physical occurrence."""
        return self._occurrence_id

    def feature(self, name):
        """Reference one feature explicitly exported by this component definition.

        The returned value identifies Forge-authored definition history, not one
        physical occurrence and not a SolidCraft feature id. All occurrences
        that reuse this definition therefore resolve the same native feature.
        """
        if (
            not isinstance(name, str)
            or not name.isidentifier()
            or name.startswith("_")
        ):
            raise ValueError("component feature name must be a public Python identifier")
        if name not in {feature_name for feature_name, _ in self.definition.features}:
            raise ValueError(
                f"{self.definition.class_name} has no exported component feature {name!r}"
            )
        return _ComponentFeatureReference(self.definition.key, name)

    def group(self, name):
        """Place this occurrence in a named native subassembly component.

        Parameters:
            name: Native group/subassembly name.

        Use when:
            Give one occurrence a useful native browser/subassembly parent.

        Limits:
            Grouping changes hierarchy only. It does not align, attach or
            otherwise create a mechanical relationship. One occurrence cannot
            belong to several different groups.

        Example:
            grouped = bracket.group("Mounting brackets")
        """
        if not isinstance(name, str) or not name.strip():
            raise ValueError("group name must be non-empty text")
        if self.group_name is not None and self.group_name != name:
            raise ValueError("an occurrence cannot belong to multiple groups")
        return replace(self, group_name=name)

    def copy(self, *, name=None, placement=None):
        """Create another occurrence of the same reusable definition.

        Parameters:
            name: Optional explicit Forge name for the new occurrence.
            placement: Optional absolute Placement for the new occurrence. When omitted, the source placement is inherited.

        Use when:
            Reuse one component definition for another physical occurrence.

        Limits:
            Attachment state is occurrence-specific and is not copied.

        Example:
            right = left.copy(name="right", placement=Placement(x=160))
        """
        if placement is not None and not isinstance(placement, Placement):
            raise TypeError("copy placement must be a Placement")
        return replace(
            self,
            placement=self.placement if placement is None else placement,
            attachment=None,
            name=name,
            _occurrence_id=_next_occurrence_id(),
        )

    def attach(self, target, *, parent=Anchor.RIGHT, child=Anchor.LEFT,
               offset=(0, 0), gap=0, angle=None, as_built=False,
               kind=None, value=None, limits=None, flip=False, name=None):
        """Create an associative relationship to another component occurrence.

        The default remains the existing rigid/planar attachment. Set
        kind="revolute" explicitly for one-axis rotational motion.

        Parameters:
            target: Parent component occurrence to attach to.
            parent: Attachment reference on target. Defaults to Anchor.RIGHT.
            child: Attachment reference on this occurrence. Defaults to Anchor.LEFT.
            offset: In-plane (u, v) offset in mm. Defaults to (0, 0).
            gap: Separation along the parent anchor normal, in mm.
            angle: Optional joint-frame rotation in degrees.
            as_built: Keep existing poses and create an as-built rigid joint.
            kind: Optional relationship kind. Only "revolute" is explicit.
            value: Initial revolute angle in degrees. Defaults to 0.
            limits: Optional (minimum, maximum) revolute limits in degrees.
            flip: Native joint-origin flip for a revolute relationship.
            name: Optional native joint name.

        Limits:
            Revolute relationships currently require zero in-plane offset.
            value and limits are fixed finite degree values.
            as_built=True requires all other relationship arguments to remain
            at their defaults.
        """
        if not isinstance(target, ModelInstance):
            raise TypeError("component attach target must be another model object")
        if kind not in (None, "revolute"):
            raise ValueError("component attach kind must be 'revolute' or omitted")
        if not isinstance(flip, bool):
            raise TypeError("component attach flip must be a bool")
        if name is not None:
            if not isinstance(name, str) or not name.strip():
                raise ValueError("component attach name must be non-empty")
            name = name.strip()

        if as_built:
            if (
                parent != Anchor.RIGHT
                or child != Anchor.LEFT
                or tuple(offset) != (0, 0)
                or gap != 0
                or angle is not None
                or kind is not None
                or value is not None
                or limits is not None
                or flip
                or name is not None
            ):
                raise ValueError(
                    "as-built attach does not take anchors, offset, gap, angle, "
                    "kind, value, limits, flip or name"
                )
            return replace(
                self,
                attachment=Attachment(
                    target=target,
                    parent=None,
                    child=None,
                    offset=(0.0, 0.0),
                    as_built=True,
                ),
            )

        parent = _resolve_anchor_reference(target, parent)
        child = _resolve_anchor_reference(self, child)
        if parent is Anchor.INNER_BOTTOM or child is Anchor.INNER_BOTTOM:
            raise ValueError("Anchor.INNER_BOTTOM is not an assembly face anchor")
        if not isinstance(offset, (tuple, list)) or len(offset) != 2:
            raise ValueError("component attach offset must be an (u, v) pair")
        face_offset = tuple(offset)
        face_offset_values = tuple(pv(item) for item in face_offset)
        if not all(isfinite(item) for item in face_offset_values):
            raise ValueError("component attach offset must be finite")
        if kind == "revolute" and any(item != 0 for item in face_offset_values):
            raise ValueError("revolute attach does not support in-plane offset")

        gap_value = pv(gap)
        if not isfinite(gap_value):
            raise ValueError("component attach gap must be finite")

        angle_value = None
        if angle is not None:
            angle_value = pv(angle)
            if not isfinite(angle_value):
                raise ValueError("component attach angle must be finite")

        revolute_value = None
        revolute_limits = None
        if kind == "revolute":
            revolute_value = 0.0 if value is None else float(pv(value))
            if not isfinite(revolute_value):
                raise ValueError("revolute attach value must be finite")
            if limits is not None:
                if not isinstance(limits, (tuple, list)) or len(limits) != 2:
                    raise ValueError("revolute attach limits must be a (min, max) pair")
                lower = float(pv(limits[0]))
                upper = float(pv(limits[1]))
                if not isfinite(lower) or not isfinite(upper):
                    raise ValueError("revolute attach limits must be finite")
                if lower > upper:
                    raise ValueError("revolute attach minimum limit exceeds maximum")
                if revolute_value < lower or revolute_value > upper:
                    raise ValueError("revolute attach value lies outside its limits")
                revolute_limits = (lower, upper)
        elif value is not None or limits is not None or flip:
            raise ValueError(
                "component attach value, limits and flip require kind='revolute'"
            )

        target_local = _anchor_local_point(target, parent)
        child_local = _anchor_local_point(self, child)

        tangent = (0.0, 0.0, 0.0)
        normal = (0.0, 0.0, 0.0)
        if parent in (
            Anchor.LEFT,
            Anchor.RIGHT,
            Anchor.FRONT,
            Anchor.BACK,
            Anchor.TOP,
            Anchor.BOTTOM,
            Anchor.CENTER,
        ):
            tangent = _face_offset(parent, face_offset)
            if parent is not Anchor.CENTER:
                normal = parent.vector

        normal_offset = tuple(
            0
            if component == 0
            else gap
            if component > 0
            else -gap
            for component in normal
        )
        target_world = tuple(
            _dim_add(
                _dim_add(
                    _dim_add(target_local[i], target.placement.position[i]),
                    tangent[i],
                ),
                normal_offset[i],
            )
            for i in range(3)
        )
        translation = tuple(
            _dim_sub(target_world[i], child_local[i])
            for i in range(3)
        )

        return replace(
            self,
            placement=replace(
                self.placement,
                x=translation[0],
                y=translation[1],
                z=translation[2],
            ),
            attachment=Attachment(
                target=target,
                parent=parent,
                child=child,
                offset=face_offset,
                gap=gap,
                angle=angle_value,
                kind=kind,
                value=revolute_value,
                limits=revolute_limits,
                flip=flip,
                name=name,
            ),
        )

    def with_drawing(
        self,
        *,
        name=None,
        template="iso-a4-part",
        sheet_name="Sheet 1",
        scale=None,
        gap_mm=20,
        views=None,
        properties=None,
        title_block=None,
        title_block_style=None,
        revision=None,
        notes=(),
        dimensions=(),
    ):
        """Add a native technical drawing for this component occurrence.

        The drawing belongs to the final design presentation, not to the
        reusable component definition. Calling this on a standalone occurrence
        therefore returns a one-occurrence Assembly carrying the drawing.
        """
        from .model_assembly import Assembly
        return Assembly((self,)).with_drawing(
            self,
            name=name,
            template=template,
            sheet_name=sheet_name,
            scale=scale,
            gap_mm=gap_mm,
            views=views,
            properties=properties,
            title_block=title_block,
            title_block_style=title_block_style,
            revision=revision,
            notes=notes,
            dimensions=dimensions,
        )

    def __add__(self, other):
        from .model_assembly import Assembly
        return Assembly((self,)) + other

    __or__ = __add__



@dataclass(frozen=True)
class _ComponentFeatureReference:
    """Definition-level reference to one explicitly exported Forge feature."""

    definition_key: tuple
    name: str


def _custom_anchor(instance, name):
    try:
        return dict(instance.definition.anchors)[name]
    except KeyError as exc:
        raise ValueError(
            f"{instance.definition.class_name} has no component anchor {name!r}"
        ) from exc


def _resolve_anchor_reference(instance, value):
    """Resolve a standard, composed, named, or direct attachment frame."""
    if isinstance(value, _DirectionSelector):
        return _selector_anchor(value)
    if isinstance(value, (Anchor, AnchorFrame, AnchorTopology)):
        return value
    if isinstance(value, str):
        try:
            return Anchor(value)
        except ValueError:
            _custom_anchor(instance, value)
            return value
    raise ValueError(
        "component attach requires a cardinal selector, Anchor, AnchorFrame, "
        "AnchorTopology or anchor name"
    )


def _anchor_local_point(instance, anchor):
    if isinstance(anchor, Anchor):
        return _anchor_point(instance, anchor)
    if isinstance(anchor, AnchorFrame):
        return anchor.origin
    if isinstance(anchor, AnchorTopology):
        return anchor.corner if anchor.corner is not None else anchor.edge
    custom = _custom_anchor(instance, anchor)
    if isinstance(custom, AnchorFrame):
        return custom.origin
    return custom.corner if custom.corner is not None else custom.edge


def _unwrap_rectangular_shape(shape):
    """Follow typed wrappers that retain the base component's nominal bounds."""
    while True:
        if isinstance(
            shape,
            (
                MaterialAssignmentShape,
                AppearanceAssignmentShape,
                FilletShape,
                ChamferShape,
                ShellShape,
                TaperedBoxShape,
                CircularPatternShape,
                RectangularPatternShape,
            ),
        ):
            shape = shape.source
            continue
        if isinstance(shape, BooleanShape):
            shape = shape.target
            continue
        return shape


def _xz_polygon_rectangle_bounds(shape):
    """Bounds for one rectangular XZ polygon extrusion.

    Typed Sketch/Profile objects are authoritative.
    """
    shape = _unwrap_rectangular_shape(shape)
    if isinstance(shape, StandaloneSketchExtrusionShape):
        plane = shape.plane
        origin = shape.origin
        plane_offset = shape.offset
        profiles = shape.profiles
        distance = shape.distance
        direction = shape.direction
        rotation = shape.rotation
    else:
        raise ValueError("not an XZ Sketch extrusion")

    if plane != "XZ" or origin is not None or rotation is not None:
        raise ValueError("not a supported XZ Sketch extrusion")
    if len(profiles) != 1:
        raise ValueError("XZ attachment rectangle requires one profile")

    profile, profile_anchor, profile_offset = profiles[0]
    if isinstance(profile, PolygonProfileShape):
        if profile.plane != "XZ":
            raise ValueError("not an XZ polygon")
        points = profile.points
    else:
        raise ValueError("not an XZ polygon")

    if profile_anchor is not None:
        raise ValueError("XZ attachment polygon uses authored coordinates")
    if any(pv(value) != 0 for value in profile_offset):
        raise ValueError("XZ attachment polygon must use the Sketch origin")
    plane_y = 0.0 if plane_offset is None else pv(plane_offset)

    if len(points) != 4:
        raise ValueError("XZ attachment rectangle requires four vertices")
    world_points = [(pv(u), -pv(v)) for u, v in points]
    xs = [point[0] for point in world_points]
    zs = [point[1] for point in world_points]
    xmin, xmax = min(xs), max(xs)
    zmin, zmax = min(zs), max(zs)
    if xmin == xmax or zmin == zmax:
        raise ValueError("degenerate XZ attachment rectangle")
    expected = {
        (xmin, zmin), (xmin, zmax), (xmax, zmin), (xmax, zmax)
    }
    if set(world_points) != expected:
        raise ValueError("XZ polygon is not an axis-aligned rectangle")

    depth = pv(distance)
    if depth <= 0:
        raise ValueError("attachment extrusion distance must be positive")
    if direction == "positive":
        ymin, ymax = plane_y, plane_y + depth
    elif direction == "negative":
        ymin, ymax = plane_y - depth, plane_y
    elif direction == "symmetric":
        ymin, ymax = plane_y - half(depth), plane_y + half(depth)
    else:
        raise ValueError("unsupported extrusion direction")

    return ((xmin, xmax), (ymin, ymax), (zmin, zmax))


def _rectangular_bounds(instance):
    """Return local axis-aligned bounds for a supported rectangular component."""
    shape = _unwrap_rectangular_shape(instance.definition.shape)

    if isinstance(shape, BoxPrimitive):
        corner = shape._bounds.minimum_corner_at(
            (0, 0, 0),
            shape.anchor.vector,
        )
        return tuple(
            (corner[index], _dim_add(corner[index], span))
            for index, span in enumerate(
                (shape.length, shape.width, shape.thickness)
            )
        )

    if isinstance(shape, PlacedBoxShape):
        box = shape.source
        if not isinstance(box, BoxPrimitive):
            raise ValueError(
                "component attach requires PlacedBoxShape to wrap a Box"
            )
        corner = box._bounds.minimum_corner_at(
            shape.point,
            shape.anchor.vector,
        )
        return tuple(
            (corner[index], _dim_add(corner[index], span))
            for index, span in enumerate(
                (box.length, box.width, box.thickness)
            )
        )

    if isinstance(shape, StandaloneSketchExtrusionShape):
        if (
            shape.plane == "XY"
            and shape.origin is None
            and shape.offset is None
            and shape.rotation is None
            and shape.direction == "positive"
            and len(shape.profiles) == 1
        ):
            profile, profile_anchor, offset = shape.profiles[0]
            if isinstance(profile, RectangleProfileShape):
                width, depth = profile.width, profile.depth
                if profile_anchor is Anchor.CENTER:
                    x = _dim_sub(offset[0], half(width))
                    y = _dim_sub(offset[1], half(depth))
                else:
                    x, y = offset
                z = 0
                return (
                    (x, _dim_add(x, width)),
                    (y, _dim_add(y, depth)),
                    (z, _dim_add(z, shape.distance)),
                )

    try:
        return _xz_polygon_rectangle_bounds(shape)
    except ValueError as exc:
        raise ValueError(
            "component attach requires a supported rectangular model"
        ) from exc


_CORNER_ANCHORS = {
    Anchor.FRONT_TOP_LEFT,
    Anchor.FRONT_TOP_RIGHT,
    Anchor.FRONT_BOTTOM_LEFT,
    Anchor.FRONT_BOTTOM_RIGHT,
    Anchor.BACK_TOP_LEFT,
    Anchor.BACK_TOP_RIGHT,
    Anchor.BACK_BOTTOM_LEFT,
    Anchor.BACK_BOTTOM_RIGHT,
}


def _anchor_point(instance, anchor):
    """Local point represented by one reusable-component anchor."""
    bounds = _rectangular_bounds(instance)
    (xmin, xmax), (ymin, ymax), (zmin, zmax) = bounds
    xmid = midpoint(xmin, xmax)
    ymid = midpoint(ymin, ymax)
    zmid = midpoint(zmin, zmax)
    points = {
        Anchor.CENTER: (xmid, ymid, zmid),
        Anchor.LEFT: (xmin, ymid, zmid),
        Anchor.RIGHT: (xmax, ymid, zmid),
        Anchor.FRONT: (xmid, ymin, zmid),
        Anchor.BACK: (xmid, ymax, zmid),
        Anchor.BOTTOM: (xmid, ymid, zmin),
        Anchor.TOP: (xmid, ymid, zmax),
        Anchor.FRONT_TOP_LEFT: (xmin, ymin, zmax),
        Anchor.FRONT_TOP_RIGHT: (xmax, ymin, zmax),
        Anchor.FRONT_BOTTOM_LEFT: (xmin, ymin, zmin),
        Anchor.FRONT_BOTTOM_RIGHT: (xmax, ymin, zmin),
        Anchor.BACK_TOP_LEFT: (xmin, ymax, zmax),
        Anchor.BACK_TOP_RIGHT: (xmax, ymax, zmax),
        Anchor.BACK_BOTTOM_LEFT: (xmin, ymax, zmin),
        Anchor.BACK_BOTTOM_RIGHT: (xmax, ymax, zmin),
    }
    if anchor not in points:
        raise ValueError(f"{anchor} is not a supported assembly anchor")
    return points[anchor]


def _corner_origin_points(instance, anchor):
    """Return edge, face and corner picks for a native SolidCraft corner origin.

    The chosen edge is the vertical left/right edge of the front/back face.
    Its topology stays the same when height changes; SolidCraft stores that
    edge, the face and the second corner edge by name, so the origin follows
    saved-design dimension changes symmetrically on both sides.
    """
    if anchor not in _CORNER_ANCHORS:
        raise ValueError("corner origin requires a corner Anchor")
    (xmin, xmax), (ymin, ymax), (zmin, zmax) = _rectangular_bounds(instance)
    xmid = midpoint(xmin, xmax)
    zmid = midpoint(zmin, zmax)

    front = anchor.value.startswith("front_")
    left = anchor.value.endswith("_left")
    top = "_top_" in anchor.value
    y = ymin if front else ymax
    x = xmin if left else xmax
    z = zmax if top else zmin
    edge = (x, y, zmid)
    on = (xmid, y, zmid)
    corner = (x, y, z)
    return edge, on, corner


def _corner_native_x(anchor):
    """Native SolidCraft clocking axis for one standard corner anchor."""
    mapping = {
        Anchor.FRONT_TOP_LEFT: (0.0, 0.0, -1.0),
        Anchor.FRONT_TOP_RIGHT: (-1.0, 0.0, 0.0),
        Anchor.FRONT_BOTTOM_RIGHT: (0.0, 0.0, 1.0),
        Anchor.FRONT_BOTTOM_LEFT: (1.0, 0.0, 0.0),
        Anchor.BACK_TOP_LEFT: (1.0, 0.0, 0.0),
        Anchor.BACK_TOP_RIGHT: (0.0, 0.0, -1.0),
        Anchor.BACK_BOTTOM_RIGHT: (-1.0, 0.0, 0.0),
        Anchor.BACK_BOTTOM_LEFT: (0.0, 0.0, 1.0),
    }
    try:
        return mapping[anchor]
    except KeyError as exc:
        raise ValueError("corner clocking requires a corner Anchor") from exc


def _corner_normal(anchor):
    """Outward normal of the front/back face owning a corner anchor."""
    if anchor not in _CORNER_ANCHORS:
        raise ValueError("corner normal requires a corner Anchor")
    return (
        (0.0, -1.0, 0.0)
        if anchor.value.startswith("front_")
        else (0.0, 1.0, 0.0)
    )


def _anchor_origin(instance, anchor, occurrence, *, position=None):
    """Build one SolidCraft joint-origin reference for one known occurrence."""
    if position is None:
        position = instance.placement.position

    def world(point):
        return [
            point[i] + position[i]
            for i in range(3)
        ]

    if anchor in _CORNER_ANCHORS:
        edge, on, corner = _corner_origin_points(instance, anchor)
        result = {
            "edge": world(edge),
            "on": world(on),
            "corner": world(corner),
        }
    else:
        result = {
            "face": world(_anchor_point(instance, anchor)),
        }

    result["occurrence"] = occurrence
    return result


def _face_offset(anchor, offset):
    """Map a two-value face offset into XYZ."""
    u, v = offset
    if anchor in (Anchor.LEFT, Anchor.RIGHT):
        return (0.0, u, v)
    if anchor in (Anchor.FRONT, Anchor.BACK):
        return (u, 0.0, v)
    if anchor in (Anchor.TOP, Anchor.BOTTOM):
        return (u, v, 0.0)
    if anchor is Anchor.CENTER:
        return (u, v, 0.0)
    if anchor in _CORNER_ANCHORS and u == 0 and v == 0:
        return (0.0, 0.0, 0.0)
    raise ValueError("unsupported assembly anchor")


def _normalize_rotation(axis, degrees):
    """Return one validated numeric axis-angle placement."""
    if degrees is None:
        raise ValueError("placement rotation requires an angle in degrees")
    if isinstance(axis, Axis):
        axis = axis.value
    if isinstance(axis, str):
        named_axes = {
            "X": (1, 0, 0),
            "Y": (0, 1, 0),
            "Z": (0, 0, 1),
        }
        try:
            axis = named_axes[axis]
        except KeyError as exc:
            raise ValueError(
                "placement rotation named axis must be X, Y or Z"
            ) from exc
    if not isinstance(axis, (tuple, list)) or len(axis) != 3:
        raise ValueError(
            "placement rotation axis must be X, Y, Z or an XYZ triple"
        )
    try:
        values = tuple(float(pv(value)) for value in axis)
        angle = float(pv(degrees))
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "placement rotation requires numeric axis and degrees"
        ) from exc
    if not all(isfinite(value) for value in (*values, angle)):
        raise ValueError("placement rotation requires finite values")
    if sum(value * value for value in values) <= 0:
        raise ValueError("placement rotation axis must be non-zero")
    return values, angle


__all__ = [
    "ModelDefinition",
    "Attachment",
    "Placement",
    "ModelInstance",
]
