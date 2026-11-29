"""Own the typed Sketch authoring scope and sketch-derived frontend results.

Inputs: sketch planes, profiles, entities, constraints and sketch operations.
Outputs: editable 2D sketch state plus typed extrude/revolve/sheet-base authoring results.
Lifecycle: Active frontend owner; 2D sketch intent remains distinct from later 3D operations.
"""
from contextvars import ContextVar
from math import isclose, isfinite

from .selectors import Anchor, Axis, AxisLine, Depth
from .shape import Shape, TypedShape
from .scalars import command_value, parameters_in, _pv as pv

_ACTIVE_SKETCH = ContextVar("scpf_active_sketch", default=None)


class ConnectedProfileShape(TypedShape):
    """One closed connected line/arc profile."""

    def __init__(self, start, segments):
        start = tuple(start)
        segments = tuple(segments)
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "segments", segments)
        super().__init__("connected_profile", (start, segments))


class OpenSketchChainShape(TypedShape):
    """One reusable open connected Sketch chain."""

    def __init__(self, sketch_name, plane, offset, start, segments):
        start = tuple(start)
        segments = tuple(segments)
        object.__setattr__(self, "sketch_name", sketch_name)
        object.__setattr__(self, "plane", plane)
        object.__setattr__(self, "offset", offset)
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "segments", segments)
        super().__init__(
            "sketch_open_chain",
            (sketch_name, plane, offset, start, segments),
        )


class SketchRectangularPatternShape(TypedShape):
    def __init__(
        self,
        source,
        count,
        spacing,
        direction,
        count2,
        spacing2,
        direction2,
        alignment,
        alignment2,
        reversed1,
        reversed2,
    ):
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "count", count)
        object.__setattr__(self, "spacing", spacing)
        object.__setattr__(self, "direction", direction)
        object.__setattr__(self, "count2", count2)
        object.__setattr__(self, "spacing2", spacing2)
        object.__setattr__(self, "direction2", direction2)
        object.__setattr__(self, "alignment", alignment)
        object.__setattr__(self, "alignment2", alignment2)
        object.__setattr__(self, "reversed", reversed1)
        object.__setattr__(self, "reversed2", reversed2)
        super().__init__(
            "sketch_pattern_rectangular",
            (
                source,
                count,
                spacing,
                direction,
                count2,
                spacing2,
                direction2,
                alignment,
                alignment2,
                reversed1,
                reversed2,
            ),
        )


class SketchMovePointsShape(TypedShape):
    def __init__(self, moves):
        moves = tuple(moves)
        object.__setattr__(self, "moves", moves)
        super().__init__("sketch_move_points", (moves,))


class SketchMirrorShape(TypedShape):
    def __init__(self, source, axis):
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "axis", axis)
        super().__init__("sketch_mirror", (source, axis))


class SketchSegmentHandle:
    """Sketch-owned reference to one straight profile segment.

    The handle carries only frontend object identity and a semantic segment
    index. Backend/native curve ids are deliberately not part of authoring.
    """

    __slots__ = ("sketch", "profile", "index")

    def __init__(self, sketch, profile, index):
        self.sketch = sketch
        self.profile = profile
        self.index = index


class SketchOrientationConstraint:
    """Authored horizontal/vertical relation on one Sketch segment."""

    __slots__ = ("segment", "orientation")

    def __init__(self, segment, orientation):
        self.segment = segment
        self.orientation = orientation


class SketchLengthDimension:
    """Authored driving length on one Sketch segment."""

    __slots__ = ("segment", "value")

    def __init__(self, segment, value):
        self.segment = segment
        self.value = value


class StandaloneSketchExtrusionShape(TypedShape):
    def __init__(
        self,
        sketch_name,
        plane,
        origin,
        offset,
        profiles,
        distance,
        direction,
        operations,
        profile_picks,
        exact_regions,
        rotation,
        constraints=(),
        dimensions=(),
    ):
        profiles = tuple(profiles)
        operations = tuple(operations)
        constraints = tuple(constraints)
        dimensions = tuple(dimensions)
        object.__setattr__(self, "sketch_name", sketch_name)
        object.__setattr__(self, "plane", plane)
        object.__setattr__(self, "origin", origin)
        object.__setattr__(self, "offset", offset)
        object.__setattr__(self, "profiles", profiles)
        object.__setattr__(self, "distance", distance)
        object.__setattr__(self, "direction", direction)
        object.__setattr__(self, "operations", operations)
        object.__setattr__(self, "profile_picks", profile_picks)
        object.__setattr__(self, "exact_regions", exact_regions)
        object.__setattr__(self, "rotation", rotation)
        object.__setattr__(self, "constraints", constraints)
        object.__setattr__(self, "dimensions", dimensions)
        super().__init__(
            "sketch_base_extrusion",
            (
                sketch_name,
                plane,
                origin,
                offset,
                profiles,
                distance,
                direction,
                operations,
                profile_picks,
                exact_regions,
                rotation,
            ),
        )


class AttachedSketchExtrusionShape(TypedShape):
    def __init__(
        self,
        sketch_name,
        target,
        parent,
        plane_info,
        profiles,
        distance,
        direction,
        operations,
        profile_picks,
        exact_regions,
        constraints=(),
        dimensions=(),
    ):
        profiles = tuple(profiles)
        operations = tuple(operations)
        constraints = tuple(constraints)
        dimensions = tuple(dimensions)
        plane_info = tuple(plane_info)
        object.__setattr__(self, "sketch_name", sketch_name)
        object.__setattr__(self, "target", target)
        object.__setattr__(self, "parent", parent)
        object.__setattr__(self, "plane_info", plane_info)
        object.__setattr__(self, "profiles", profiles)
        object.__setattr__(self, "distance", distance)
        object.__setattr__(self, "direction", direction)
        object.__setattr__(self, "operations", operations)
        object.__setattr__(self, "profile_picks", profile_picks)
        object.__setattr__(self, "exact_regions", exact_regions)
        object.__setattr__(self, "constraints", constraints)
        object.__setattr__(self, "dimensions", dimensions)
        super().__init__(
            "explicit_sketch_extrusion",
            (
                sketch_name,
                target,
                parent,
                plane_info,
                profiles,
                distance,
                direction,
                operations,
                profile_picks,
                exact_regions,
            ),
        )


class SketchRevolveShape(TypedShape):
    def __init__(
        self,
        sketch_name,
        plane,
        origin,
        offset,
        profiles,
        angle,
        axis,
        direction,
        operations,
        rotation,
        constraints=(),
        dimensions=(),
    ):
        profiles = tuple(profiles)
        operations = tuple(operations)
        constraints = tuple(constraints)
        dimensions = tuple(dimensions)
        object.__setattr__(self, "sketch_name", sketch_name)
        object.__setattr__(self, "plane", plane)
        object.__setattr__(self, "origin", origin)
        object.__setattr__(self, "offset", offset)
        object.__setattr__(self, "profiles", profiles)
        object.__setattr__(self, "angle", angle)
        object.__setattr__(self, "axis", axis)
        object.__setattr__(self, "direction", direction)
        object.__setattr__(self, "operations", operations)
        object.__setattr__(self, "rotation", rotation)
        object.__setattr__(self, "constraints", constraints)
        object.__setattr__(self, "dimensions", dimensions)
        super().__init__(
            "sketch_base_revolve",
            (
                sketch_name,
                plane,
                origin,
                offset,
                profiles,
                angle,
                axis,
                direction,
                operations,
                rotation,
            ),
        )

_COORDINATE_DEFINED_PROFILE_KINDS = frozenset(
    {
        "polygon",
        "connected_profile",
        "text",
        "slot_center_to_center",
        "slot_overall",
        "slot_center_point",
        "slot_arc_three_point",
        "slot_arc_center",
    }
)


def _coordinate_defined(profile):
    """Return whether a 2D profile owns authored sketch-local coordinates."""

    return profile.kind in _COORDINATE_DEFINED_PROFILE_KINDS


def register_profile(profile):
    """Capture authored 2D geometry only while an explicit Sketch is active."""
    sketch = _ACTIVE_SKETCH.get()
    if sketch is not None:
        # Polygon vertices and text insertion points already carry their own
        # sketch-local placement. Dimension-defined primitives use the semantic
        # Sketch centre by default.
        anchor = None if _coordinate_defined(profile) else Anchor.CENTER
        sketch._store_profile(profile, anchor=anchor, offset=(0, 0))
    return profile



def _connected_point(value, label):
    """Validate one authored sketch-local point without baking expressions."""

    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise ValueError(f"{label} must be an (x, y) point")
    result = tuple(value)
    for coordinate in result:
        if isinstance(coordinate, bool):
            raise ValueError(f"{label} must contain finite CAD coordinates")
        try:
            concrete = pv(coordinate)
        except TypeError as exc:
            raise ValueError(
                f"{label} must contain finite CAD coordinates"
            ) from exc
        if not isfinite(concrete):
            raise ValueError(f"{label} must contain finite CAD coordinates")
    return result


def _connected_point_values(point):
    return tuple(float(pv(value)) for value in point)


def _connected_coordinate_key(value):
    native = command_value(value)
    if isinstance(native, str):
        return (
            "expression",
            str(native),
            tuple(getattr(native, "parameters", ())),
        )
    return ("number", float(pv(value)))


def _same_authored_point(left, right):
    return all(
        _connected_coordinate_key(a) == _connected_coordinate_key(b)
        for a, b in zip(left, right)
    )


class _ConnectedProfileBuilder:
    """Record one closed mixed line/arc profile inside an active Sketch."""

    def __init__(self, sketch, start):
        self._sketch = sketch
        self._start = _connected_point(start, "connected profile start")
        self._current = self._start
        self._segments = []
        self._closed = False
        self._profile = None

    def _require_active(self):
        if self._closed:
            raise ValueError("connected profile is already closed")
        if (
            self._sketch._closed
            or self._sketch._token is None
            or _ACTIVE_SKETCH.get() is not self._sketch
        ):
            raise ValueError(
                "connected profile must be authored inside its Sketch scope"
            )

    def line_to(self, end):
        """Add one straight segment from the current endpoint."""

        self._require_active()
        end = _connected_point(end, "connected line endpoint")
        if _connected_point_values(end) == _connected_point_values(self._current):
            raise ValueError("connected profile line must have non-zero length")
        self._segments.append(("line", self._current, end))
        self._current = end
        return self

    def arc_through_to(self, end, *, through):
        """Add one circular three-point arc from the current endpoint."""

        self._require_active()
        end = _connected_point(end, "connected arc endpoint")
        through = _connected_point(through, "connected arc through point")
        start_values = _connected_point_values(self._current)
        end_values = _connected_point_values(end)
        through_values = _connected_point_values(through)
        if (
            start_values == end_values
            or start_values == through_values
            or end_values == through_values
        ):
            raise ValueError("connected three-point arc points must be distinct")
        cross = (
            (through_values[0] - start_values[0])
            * (end_values[1] - start_values[1])
            - (through_values[1] - start_values[1])
            * (end_values[0] - start_values[0])
        )
        if abs(cross) <= 1e-9:
            raise ValueError("connected three-point arc must not be collinear")
        self._segments.append(
            ("arc_three_point", self._current, end, through)
        )
        self._current = end
        return self

    def arc_center_to(self, end, *, center, clockwise=False):
        """Add one circular center-point arc from the current endpoint."""

        self._require_active()
        if not isinstance(clockwise, bool):
            raise TypeError("connected arc clockwise must be True or False")
        end = _connected_point(end, "connected arc endpoint")
        center = _connected_point(center, "connected arc center")
        start_values = _connected_point_values(self._current)
        end_values = _connected_point_values(end)
        center_values = _connected_point_values(center)
        if start_values == end_values:
            raise ValueError("connected center-point arc endpoints must differ")
        start_radius = (
            (start_values[0] - center_values[0]) ** 2
            + (start_values[1] - center_values[1]) ** 2
        ) ** 0.5
        end_radius = (
            (end_values[0] - center_values[0]) ** 2
            + (end_values[1] - center_values[1]) ** 2
        ) ** 0.5
        if start_radius <= 1e-9 or end_radius <= 1e-9:
            raise ValueError("connected center-point arc radius must be positive")
        if not isclose(
            start_radius,
            end_radius,
            rel_tol=1e-9,
            abs_tol=1e-9,
        ):
            raise ValueError(
                "connected center-point arc endpoints must share one radius"
            )
        self._segments.append(
            (
                "arc_center_point",
                self._current,
                end,
                center,
                clockwise,
            )
        )
        self._current = end
        return self

    def close(self):
        """Validate authored closure and register one complete Sketch profile."""

        self._require_active()
        if len(self._segments) < 2:
            raise ValueError(
                "connected profile requires at least two authored segments"
            )
        if not _same_authored_point(self._current, self._start):
            raise ValueError(
                "connected profile final endpoint must match its authored start"
            )
        profile = ConnectedProfileShape(
            self._start,
            tuple(self._segments),
        )
        self._sketch._store_profile(
            profile,
            anchor=None,
            offset=(0, 0),
        )
        self._closed = True
        self._profile = profile
        return profile


class _ConnectedChainBuilder:
    """Record one open connected line/tangent-arc chain in an active Sketch."""

    def __init__(self, sketch, start):
        self._sketch = sketch
        self._start = _connected_point(start, "open chain start")
        self._current = self._start
        self._segments = []
        self._finished = False
        self._shape = None

    def _require_active(self):
        if self._finished:
            raise ValueError("open connected chain is already finished")
        if (
            self._sketch._closed
            or self._sketch._token is None
            or _ACTIVE_SKETCH.get() is not self._sketch
        ):
            raise ValueError(
                "open connected chain must be authored inside its Sketch scope"
            )

    def line_to(self, end):
        """Add one connected straight segment."""

        self._require_active()
        end = _connected_point(end, "open chain line endpoint")
        if _connected_point_values(end) == _connected_point_values(self._current):
            raise ValueError("open chain line must have non-zero length")
        self._segments.append(("line", self._current, end))
        self._current = end
        return self

    def tangent_arc_to(self, end):
        """Add one native tangent arc after an authored line segment."""

        self._require_active()
        if not self._segments or self._segments[-1][0] != "line":
            raise ValueError(
                "open chain tangent arc currently requires a preceding line"
            )
        end = _connected_point(end, "open chain tangent arc endpoint")
        if any(isinstance(command_value(value), str) for value in end):
            raise ValueError(
                "open chain tangent arc endpoint must be fixed numeric geometry"
            )
        if _connected_point_values(end) == _connected_point_values(self._current):
            raise ValueError("open chain tangent arc must have non-zero extent")
        self._segments.append(("arc_tangent", self._current, end))
        self._current = end
        return self

    def finish(self):
        """Register and return one reusable open Sketch-chain Shape."""

        self._require_active()
        if not self._segments:
            raise ValueError("open connected chain requires at least one segment")
        if _same_authored_point(self._current, self._start):
            raise ValueError("open connected chain must remain open")
        shape = OpenSketchChainShape(
            self._sketch.name,
            self._sketch.plane,
            self._sketch.offset,
            self._start,
            tuple(self._segments),
        )
        self._sketch._chains.append(shape)
        self._finished = True
        self._shape = shape
        return shape


class Sketch:
    """Create an explicit named 2D sketch scope.

    Parameters:
        name: Native sketch name. Defaults to "Profile".
        on: Optional existing Shape whose surface supports the sketch.
        parent: Anchor selecting the supporting surface when on= is used. Defaults to Anchor.TOP.
        plane: Explicit sketch plane: "XY", "XZ" or "YZ". Defaults to "XY" when on= is not used. With on=, an explicit plane is world-based while on= still selects the body modified by the extrusion.
        origin: Optional explicit 3D origin for an explicit plane, in mm. May be used with on= when the Sketch should modify an existing body from a fixed world plane.
        offset: Optional signed offset from a standalone origin plane, in mm.
        rotation: Optional fixed (x, y, z) rotation in degrees for an explicit world-frame Sketch. Rotations are applied X, then Y, then Z.

    Use when:
        Author one or more 2D profiles before creating a 3D extrusion. A
        Sketch may be standalone on XY/XZ/YZ or supported by an existing Shape.

    Limits:
        Sketch(on=target) selects the body modified by the later extrusion.
        With the default parent=Anchor.TOP, Forge selects the largest +Z planar
        face at replay time. An explicit plane/origin bypasses face lookup.
        BOTTOM/CENTER relative placement still requires supported base metadata.
        offset remains a standalone-plane option. Leave the with-scope before
        extruding.

    Example:
        with Sketch(name="Base", plane="XY") as sketch:
            Rectangle2D(80, 50)
    """

    def __init__(self, *, name="Profile", on=None, parent=Anchor.TOP, plane=None, origin=None, offset=None, rotation=None):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Sketch name must be non-empty")
        if on is not None and not isinstance(on, Shape):
            raise TypeError("Sketch on= must be an existing Shape")
        if on is None and plane is None:
            plane = "XY"
        try:
            parent = Anchor(parent)
        except ValueError as exc:
            raise ValueError("Sketch parent must be an Anchor") from exc
        if plane is not None and plane not in ("XY", "XZ", "YZ"):
            raise ValueError("Sketch plane must be XY, XZ or YZ")
        self.name = name
        self.on = on
        self.parent = parent
        if origin is not None:
            if plane not in ("XY", "XZ", "YZ"):
                raise ValueError("Sketch origin requires an explicit XY, XZ or YZ plane")
            if not isinstance(origin, (list, tuple)) or len(origin) != 3:
                raise ValueError("Sketch origin must be a 3D coordinate")
            for coordinate in origin:
                pv(coordinate)
        self.origin = tuple(origin) if origin is not None else None
        if rotation is not None:
            if plane not in ("XY", "XZ", "YZ"):
                raise ValueError(
                    "Sketch rotation requires an explicit XY, XZ or YZ plane"
                )
            if not isinstance(rotation, (list, tuple)) or len(rotation) != 3:
                raise ValueError("Sketch rotation must be an (x, y, z) degree tuple")
            normalized_rotation = []
            for angle in rotation:
                if isinstance(angle, bool) or not isinstance(angle, (int, float)):
                    raise ValueError("Sketch rotation must contain fixed numeric degrees")
                value = float(angle)
                if not isfinite(value):
                    raise ValueError("Sketch rotation must contain finite degrees")
                normalized_rotation.append(value)
            rotation = tuple(normalized_rotation)
        self.rotation = rotation
        if offset is not None:
            if on is not None or origin is not None or rotation is not None:
                raise ValueError(
                    "Sketch offset cannot be combined with on=, origin or rotation"
                )
            pv(offset)
        self.offset = offset
        self.plane = plane
        self._profiles = []
        self._operations = []
        self._profile_builders = []
        self._chain_builders = []
        self._chains = []
        self._constraints = []
        self._dimensions = []
        self._closed = False
        self._token = None

    def __enter__(self):
        if self._closed or self._token is not None:
            raise ValueError("Sketch scope cannot be re-entered")
        self._token = _ACTIVE_SKETCH.set(self)
        return self

    def __exit__(self, exc_type, exc, tb):
        _ACTIVE_SKETCH.reset(self._token)
        self._token = None
        if exc_type is None:
            if any(
                not builder._closed
                for builder in self._profile_builders
            ):
                raise ValueError(
                    "connected profile must be closed before leaving the Sketch"
                )
            if any(
                not builder._finished
                for builder in self._chain_builders
            ):
                raise ValueError(
                    "open connected chain must be finished before leaving the Sketch"
                )
            if not self._profiles and not self._chains:
                raise ValueError(
                    "Sketch must contain at least one profile or open chain"
                )
            self._closed = True
        return False

    def chain(self, *, start):
        """Start one reusable open connected line/tangent-arc chain."""

        if (
            self._closed
            or self._token is None
            or _ACTIVE_SKETCH.get() is not self
        ):
            raise ValueError(
                "open connected chain must be started inside the Sketch scope"
            )
        if self.on is not None:
            raise ValueError(
                "open connected chain currently requires a standalone Sketch"
            )
        if self.origin is not None:
            raise ValueError(
                "open connected chain does not yet support explicit Sketch origin"
            )
        if self.rotation is not None:
            raise ValueError(
                "open connected chain does not yet support Sketch rotation"
            )
        builder = _ConnectedChainBuilder(self, start)
        self._chain_builders.append(builder)
        return builder

    def line(self, *, start, end):
        """Author and return one reusable straight Sketch line.

        Parameters:
            start: Sketch-local (x, y) start point. Coordinates may retain
                Parameter/Expression dependencies.
            end: Sketch-local (x, y) end point. Coordinates may retain
                Parameter/Expression dependencies.

        Use when:
            A downstream native feature needs one authored Sketch curve with
            stable identity, for example `Shape.fold(line=...)`.

        Limits:
            This is the one-line convenience form of `Sketch.chain()` and
            currently follows the same standalone Sketch restrictions.
        """
        builder = self.chain(start=start)
        builder.line_to(end)
        return builder.finish()

    def profile(self, *, start):
        """Start one connected mixed line/arc profile in this Sketch."""

        if (
            self._closed
            or self._token is None
            or _ACTIVE_SKETCH.get() is not self
        ):
            raise ValueError(
                "connected profile must be started inside the Sketch scope"
            )
        builder = _ConnectedProfileBuilder(self, start)
        self._profile_builders.append(builder)
        return builder

    def _store_profile(self, profile, *, anchor, offset):
        """Store one profile placement without applying public anchor defaults."""
        self._profiles = [
            row for row in self._profiles
            if row[0] is not profile
        ]
        self._profiles.append((profile, anchor, tuple(offset)))

    def add(self, profile, *, anchor=None, offset=(0, 0)):
        """Add and place a supported 2D profile in this Sketch.

        Parameters:
            profile: Supported 2D Shape such as Rectangle2D, Circle2D, Polygon2D or a Slot constructor result.
            anchor: Optional profile datum. Dimension-defined profiles default to Anchor.CENTER; coordinate-defined profiles keep their own coordinates.
            offset: Sketch-local (u, v) displacement in mm. Defaults to (0, 0).

        Use when:
            Add a profile explicitly or apply a deliberate sketch-local
            offset. Dimension-defined profiles default to semantic CENTER.
            Polygon2D, Text2D and native Slot profiles keep their authored
            coordinates.

        Limits:
            Explicit Anchor.CENTER is supported for Circle2D, Rectangle2D and
            RoundedRectangle2D. Polygon2D, Text2D and native Slot profiles
            define their own sketch-local coordinates; leave anchor=None for
            those profile types.

        Example:
            sketch.add(Circle2D(d=8), anchor=Anchor.CENTER, offset=(20, 0))
        """
        if self._closed:
            raise ValueError("cannot add geometry after leaving the Sketch scope")
        if not isinstance(profile, Shape) or profile.kind not in (
            "circle",
            "rectangle",
            "rounded_rectangle",
            "text",
            "polygon",
            "connected_profile",
            "slot_center_to_center",
            "slot_overall",
            "slot_center_point",
            "slot_arc_three_point",
            "slot_arc_center",
        ):
            raise ValueError(
                "Sketch supports Circle2D, Rectangle2D, Polygon2D, "
                "RoundedRectangle2D, connected profiles, Text2D or native "
                "Slot profiles"
            )

        coordinate_defined = _coordinate_defined(profile)
        if anchor is None:
            anchor = None if coordinate_defined else Anchor.CENTER
        else:
            try:
                anchor = Anchor(anchor)
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    "Sketch profile anchor must be Anchor.CENTER or None"
                ) from exc
            if anchor is not Anchor.CENTER:
                raise ValueError(
                    "Sketch profile anchor currently supports CENTER only"
                )
            if coordinate_defined:
                raise ValueError(
                    f"{profile.kind} profiles define their own sketch-local "
                    "coordinates; CENTER is not supported for this profile yet"
                )

        if not isinstance(offset, (tuple, list)) or len(offset) != 2:
            raise ValueError("Sketch offset must be an (x, y) pair")
        for value in offset:
            pv(value)

        # The constructor may already have been captured automatically inside
        # this scope. Explicit add() replaces that placement.
        self._store_profile(
            profile,
            anchor=anchor,
            offset=tuple(offset),
        )
        return profile

    def segment(self, profile, index):
        """Return one Sketch-owned straight segment handle.

        The first qualified constraint slice supports Polygon2D segments.
        Segment i runs from point i to point (i + 1) modulo the polygon size.
        """
        if self._closed or self._token is None or _ACTIVE_SKETCH.get() is not self:
            raise ValueError(
                "Sketch segment handles must be created inside the Sketch scope"
            )
        if not any(row[0] is profile for row in self._profiles):
            raise ValueError("Sketch segment profile must belong to this Sketch")
        from .profiles import PolygonProfileShape
        if not isinstance(profile, PolygonProfileShape):
            raise ValueError(
                "Sketch segment constraints currently support Polygon2D profiles"
            )
        if type(index) is not int or not 0 <= index < len(profile.points):
            raise ValueError("Sketch segment index is outside the profile")
        return SketchSegmentHandle(self, profile, index)

    def _require_segment_handle(self, segment):
        if not isinstance(segment, SketchSegmentHandle):
            raise TypeError("Sketch constraint requires a Sketch segment handle")
        if segment.sketch is not self:
            raise ValueError("Sketch segment handle belongs to another Sketch")
        if not any(row[0] is segment.profile for row in self._profiles):
            raise ValueError("Sketch segment profile no longer belongs to this Sketch")
        return segment

    def _orient_segment(self, segment, orientation):
        if self._closed or self._token is None or _ACTIVE_SKETCH.get() is not self:
            raise ValueError(
                "Sketch constraints must be authored inside the Sketch scope"
            )
        segment = self._require_segment_handle(segment)
        existing = [
            constraint for constraint in self._constraints
            if constraint.segment.profile is segment.profile
            and constraint.segment.index == segment.index
        ]
        if existing:
            raise ValueError(
                "Sketch segment already has an orientation constraint"
            )
        self._constraints.append(
            SketchOrientationConstraint(segment, orientation)
        )
        return segment

    def horizontal(self, segment):
        """Constrain one Sketch segment horizontally."""
        return self._orient_segment(segment, "horizontal")

    def vertical(self, segment):
        """Constrain one Sketch segment vertically."""
        return self._orient_segment(segment, "vertical")

    def length(self, segment, value):
        """Add one positive driving length dimension to a Sketch segment."""
        if self._closed or self._token is None or _ACTIVE_SKETCH.get() is not self:
            raise ValueError(
                "Sketch dimensions must be authored inside the Sketch scope"
            )
        segment = self._require_segment_handle(segment)
        if isinstance(value, bool):
            raise TypeError("Sketch segment length must be a CAD dimension")
        concrete = pv(value)
        if not isfinite(concrete) or concrete <= 0:
            raise ValueError("Sketch segment length must be positive and finite")
        if any(
            dimension.segment.profile is segment.profile
            and dimension.segment.index == segment.index
            for dimension in self._dimensions
        ):
            raise ValueError(
                "Sketch segment already has a driving length dimension"
            )
        self._dimensions.append(SketchLengthDimension(segment, value))
        return segment

    def _require_entity_source(self, source):
        """Require one profile or sketch-operation result from this Sketch."""
        if not isinstance(source, Shape):
            raise TypeError("sketch pattern/mirror source must be sketch geometry")
        if any(profile is source for profile, _anchor, _offset in self._profiles):
            return source
        if any(operation is source for operation in self._operations):
            return source
        raise ValueError("sketch pattern/mirror source must belong to this Sketch")

    @staticmethod
    def _pattern_direction(direction, label):
        if isinstance(direction, Axis):
            if direction is Axis.X:
                return (1.0, 0.0)
            if direction is Axis.Y:
                return (0.0, 1.0)
            raise ValueError(f"{label} supports Axis.X or Axis.Y in a 2D Sketch")
        if not isinstance(direction, (tuple, list)) or len(direction) != 2:
            raise ValueError(
                f"{label} must be Axis.X, Axis.Y or a fixed (x, y) vector"
            )
        vector = tuple(float(pv(value)) for value in direction)
        if not all(isfinite(value) for value in vector):
            raise ValueError(f"{label} must contain finite numeric values")
        if sum(value * value for value in vector) <= 0:
            raise ValueError(f"{label} must be non-zero")
        return vector

    def rectangular_pattern(
        self,
        source,
        *,
        count,
        spacing,
        direction=Axis.X,
        count2=1,
        spacing2=None,
        direction2=None,
        alignment="right",
        alignment2="right",
        reversed=False,
        reversed2=False,
    ):
        """Repeat a profile or earlier Sketch result with a native rectangular pattern.

        Parameters:
            source: A profile already in this Sketch, or a result returned by rectangular_pattern() or mirror() in the same Sketch.
            count: Number of instances in the first direction, including the original. Use a whole number from 1 to 500; a dimensionless Parameter may remain editable in SolidCraft.
            spacing: Distance between instances in the first direction, in mm. A length Parameter may remain editable in SolidCraft.
            direction: First sketch-local direction: Axis.X, Axis.Y or a fixed non-zero (x, y) vector. Defaults to Axis.X.
            count2: Number of instances in the second direction, including the original. Use a whole number from 1 to 500. Defaults to 1.
            spacing2: Optional distance between instances in the second direction, in mm. When omitted, SolidCraft uses the first spacing.
            direction2: Optional second sketch-local direction: Axis.X, Axis.Y or a fixed non-zero (x, y) vector. When omitted, SolidCraft uses the direction perpendicular to the first.
            alignment: Position of the original along the first direction: "left", "center" or "right". Defaults to "right".
            alignment2: Position of the original along the second direction: "left", "center" or "right". Defaults to "right".
            reversed: Reverse placement along the first direction. Defaults to False.
            reversed2: Reverse placement along the second direction. Defaults to False.

        Use when:
            Repeat one Circle, Slot or other supported profile without drawing
            every copy separately. The returned Sketch result represents the
            source plus its copies and may be passed to mirror() or another
            supported Sketch operation.

        Limits:
            The operation must be authored inside the active Sketch. Current
            native qualification covers attached Sketch(on=...) use. The two
            counts may create at most 500 instances in total. Per-instance
            suppression is not supported. SolidCraft 0.42 stores the curves
            selected by a mirror when that mirror is created. If a pattern
            later creates extra curves after its count changes, those new
            curves are not added to that existing mirror automatically.

        Example:
            with Sketch(name="Holes", on=board, parent=Anchor.TOP) as sketch:
                circle = Circle2D(d=8)
                row = sketch.rectangular_pattern(
                    circle, count=4, spacing=25, direction=Axis.X
                )

            with Sketch(name="Slots", on=board, parent=Anchor.TOP) as sketch:
                slot = SlotCenterToCenter2D((0, 0), (20, 0), 8)
                pair = sketch.rectangular_pattern(
                    slot, count=2, spacing=30, direction=Axis.Y
                )
        """
        if self._closed or self._token is None:
            raise ValueError("sketch pattern must be authored inside the Sketch scope")
        source = self._require_entity_source(source)
        if isinstance(count, bool):
            raise ValueError("sketch pattern count must be a whole number from 1 to 500")
        if isinstance(count2, bool):
            raise ValueError("sketch pattern count2 must be a whole number from 1 to 500")
        count_value = pv(count)
        count2_value = pv(count2)
        if (
            not isfinite(count_value)
            or not 1 <= count_value <= 500
            or not count_value.is_integer()
        ):
            raise ValueError("sketch pattern count must be a whole number from 1 to 500")
        if (
            not isfinite(count2_value)
            or not 1 <= count2_value <= 500
            or not count2_value.is_integer()
        ):
            raise ValueError("sketch pattern count2 must be a whole number from 1 to 500")
        if count_value * count2_value > 500:
            raise ValueError("sketch pattern supports at most 500 total instances")
        if not isfinite(pv(spacing)):
            raise ValueError("sketch pattern spacing must be finite")
        if spacing2 is not None and not isfinite(pv(spacing2)):
            raise ValueError("sketch pattern spacing2 must be finite")
        if alignment not in ("left", "center", "right"):
            raise ValueError("sketch pattern alignment must be left, center or right")
        if alignment2 not in ("left", "center", "right"):
            raise ValueError("sketch pattern alignment2 must be left, center or right")
        if not isinstance(reversed, bool) or not isinstance(reversed2, bool):
            raise TypeError("sketch pattern reversed flags must be True or False")

        dir1 = self._pattern_direction(direction, "sketch pattern direction")
        dir2 = (
            None
            if direction2 is None
            else self._pattern_direction(direction2, "sketch pattern direction2")
        )
        operation = SketchRectangularPatternShape(
            source,
            count,
            spacing,
            dir1,
            count2,
            spacing2,
            dir2,
            alignment,
            alignment2,
            reversed,
            reversed2,
        )
        self._operations.append(operation)
        return operation

    def move_points(self, moves):
        """Move several existing connected-profile points in one native solve.

        Source and target values are fixed sketch-local (x, y) points. Forge
        resolves the source points to native curve-point references; callers
        never provide SolidCraft ids. This edits the Sketch itself and does
        not create a separate timeline feature.
        """
        if self._closed or self._token is None:
            raise ValueError(
                "sketch move_points must be authored inside the Sketch scope"
            )
        if not self._profiles:
            raise ValueError(
                "sketch move_points requires an already-authored profile"
            )
        if self._operations:
            raise ValueError(
                "sketch move_points must be the only Sketch edit operation"
            )
        items = moves.items() if isinstance(moves, dict) else moves
        try:
            items = tuple(items)
        except TypeError as exc:
            raise TypeError(
                "sketch move_points requires source/target pairs"
            ) from exc
        if not items:
            raise ValueError("sketch move_points requires at least one move")

        normalized = []
        for item in items:
            if not isinstance(item, (tuple, list)) or len(item) != 2:
                raise TypeError(
                    "each sketch move must be a (source, target) pair"
                )
            source, target = item

            def point2(value, label):
                if not isinstance(value, (tuple, list)) or len(value) != 2:
                    raise ValueError(f"{label} must be an XY point")
                if any(
                    isinstance(component, bool)
                    or not isinstance(component, (int, float))
                    or not isfinite(float(component))
                    for component in value
                ):
                    raise ValueError(
                        f"{label} must contain fixed finite numbers"
                    )
                return (float(value[0]), float(value[1]))

            normalized.append((
                point2(source, "sketch move source"),
                point2(target, "sketch move target"),
            ))

        operation = SketchMovePointsShape(tuple(normalized))
        self._operations.append(operation)
        return operation
    def mirror(self, source, *, axis):
        """Mirror a profile or earlier Sketch result over the sketch X or Y axis.

        Parameters:
            source: A profile already in this Sketch, or a result returned by rectangular_pattern() or mirror() in the same Sketch.
            axis: Mirror axis. Use Axis.X, Axis.Y, "x" or "y".

        Use when:
            Create symmetric sketch geometry from a Circle, Slot, pattern result
            or earlier mirror result. The returned Sketch result contains the
            mirrored copies and may be used by a later supported Sketch
            operation.

        Limits:
            The operation must be authored inside the active Sketch. Current
            native qualification covers attached Sketch(on=...) use. Only the
            sketch X and Y origin axes are supported. SolidCraft 0.42 stores
            the curves selected when the mirror is created. If an upstream
            pattern later creates extra curves after its count changes, those
            new curves are not added to that existing mirror automatically.

        Example:
            with Sketch(name="Holes", on=board, parent=Anchor.TOP) as sketch:
                circle = Circle2D(d=8)
                sketch.mirror(circle, axis=Axis.Y)

            with Sketch(name="Slots", on=board, parent=Anchor.TOP) as sketch:
                slot = SlotCenterToCenter2D((0, 0), (20, 0), 8)
                pair = sketch.rectangular_pattern(
                    slot, count=2, spacing=30, direction=Axis.X
                )
                sketch.mirror(pair, axis=Axis.X)
        """
        if self._closed or self._token is None:
            raise ValueError("sketch mirror must be authored inside the Sketch scope")
        source = self._require_entity_source(source)
        if isinstance(axis, Axis):
            if axis not in (Axis.X, Axis.Y):
                raise ValueError("sketch mirror axis must be Axis.X or Axis.Y")
            line = axis.value.lower()
        elif isinstance(axis, str) and axis.lower() in ("x", "y"):
            line = axis.lower()
        else:
            raise ValueError("sketch mirror axis must be Axis.X, Axis.Y, 'x' or 'y'")
        operation = SketchMirrorShape(source, line)
        self._operations.append(operation)
        return operation

    def sheet_metal(
        self,
        *,
        thickness,
        bend_radius,
        k_factor=0.5,
        rule_name="Forge Sheet",
    ):
        """Create a native sheet-metal body from this closed flat Sketch.

        Parameters:
            thickness: Sheet thickness in mm.
            bend_radius: Default inside bend radius in mm.
            k_factor: Neutral-axis K-factor. Must be greater than 0 and less than 1. Defaults to 0.5.
            rule_name: Native SolidCraft sheet-rule name. Defaults to "Forge Sheet".

        Use when:
            Start a fabricated sheet part from its flat blank before applying
            holes, folds, hems or other sheet-metal features.

        Limits:
            The first qualified form requires one standalone XY Sketch with one
            closed profile. Leave the Sketch scope before creating the sheet.

        Example:
            with Sketch(name="Blank", plane="XY") as blank:
                Rectangle2D(80, 40)
            sheet = blank.sheet_metal(
                thickness=2,
                bend_radius=2,
                k_factor=0.5,
            )
        """
        if not self._closed:
            raise ValueError("leave the Sketch scope before creating sheet metal")
        if self.on is not None:
            raise ValueError("sheet_metal() requires a standalone Sketch")
        if self.plane != "XY" or self.rotation is not None:
            raise ValueError(
                "sheet_metal() currently requires an unrotated XY Sketch"
            )
        if len(self._profiles) != 1:
            raise ValueError(
                "sheet_metal() currently requires exactly one closed profile"
            )
        if pv(thickness) <= 0:
            raise ValueError("sheet metal thickness must be positive")
        if pv(bend_radius) <= 0:
            raise ValueError("sheet metal bend_radius must be positive")
        k = pv(k_factor)
        if not isfinite(k) or not 0 < k < 1:
            raise ValueError("sheet metal k_factor must be between 0 and 1")
        if not isinstance(rule_name, str) or not rule_name.strip():
            raise ValueError("sheet metal rule_name must be non-empty")

        if self._constraints or self._dimensions:
            raise ValueError(
                "Sketch constraints are not yet supported by sheet_metal()"
            )
        from .sheet_metal import SheetBaseShape
        return SheetBaseShape(
            self.name,
            self.plane,
            self.origin,
            self.offset,
            tuple(self._profiles),
            tuple(self._operations),
            thickness,
            bend_radius,
            k_factor,
            rule_name,
        )

    def extrude(
        self,
        distance,
        *,
        sym=False,
        profiles=None,
        exact_regions=False,
    ):
        """Extrude selected profiles from a completed Sketch.

        Parameters:
            distance: Extrusion distance in mm, or Depth.THROUGH_ALL for an attached Sketch. Positive finite distances follow the plane normal; negative reverses it. THROUGH_ALL cuts through the attached target from the selected support face.
            sym: When True, split a positive distance equally across both sides of the sketch plane. Defaults to False.
            profiles: Optional non-empty sequence of fixed sketch-local (x, y) points. Each point selects the closed profile containing it. Leave None to extrude every profile.
            exact_regions: When True, each profile point selects exactly the SolidCraft region containing that point. Only valid together with profiles=. Defaults to False.

        Use when:
            Leave the Sketch context and create or cut material normal to the
            sketch plane. Use profiles= when the Sketch contains more closed
            regions than the extrusion should use.

        Limits:
            A standalone Sketch requires a finite non-zero distance.
            Depth.THROUGH_ALL is only meaningful for a Sketch attached to an
            existing Shape and cannot be combined with sym=True. Profile pick
            points must be fixed finite numbers; Parameters and expressions are
            not accepted because SolidCraft 0.42 profile points are numeric.

        Example:
            cut = sketch.extrude(
                Depth.THROUGH_ALL,
                profiles=[(-30, 0), (-10, 0), (30, 0)],
                exact_regions=True,
            )
        """
        if not self._closed:
            raise ValueError("leave the Sketch scope before extruding it")
        if not isinstance(sym, bool):
            raise TypeError("Sketch extrusion sym must be True or False")
        if not isinstance(exact_regions, bool):
            raise TypeError(
                "Sketch extrusion exact_regions must be True or False"
            )

        if profiles is None:
            profile_picks = None
            if exact_regions:
                raise ValueError(
                    "Sketch extrusion exact_regions requires profiles="
                )
        else:
            if not isinstance(profiles, (list, tuple)) or not profiles:
                raise ValueError(
                    "Sketch extrusion profiles must be a non-empty sequence "
                    "of (x, y) points"
                )
            normalized = []
            for point in profiles:
                if not isinstance(point, (list, tuple)) or len(point) != 2:
                    raise ValueError(
                        "each Sketch extrusion profile point must have x and y"
                    )
                values = []
                for coordinate in point:
                    if (
                        isinstance(coordinate, bool)
                        or not isinstance(coordinate, (int, float))
                        or not isfinite(coordinate)
                    ):
                        raise ValueError(
                            "Sketch extrusion profile points must contain "
                            "fixed finite numbers"
                        )
                    values.append(float(coordinate))
                normalized.append(tuple(values))
            profile_picks = tuple(normalized)

        if distance is Depth.THROUGH_ALL:
            if sym:
                raise ValueError("Depth.THROUGH_ALL cannot be combined with sym=True")
            native_distance = distance
            # SolidCraft defaults through-all extrusion to the positive sketch
            # normal. A TOP support face points away from the target body, so
            # that cut must explicitly run in the negative direction.
            direction = (
                "negative"
                if self.on is not None
                and self.plane is None
                and self.parent is Anchor.TOP
                else "positive"
            )
        else:
            value = pv(distance)
            if value == 0:
                raise ValueError("Sketch extrusion distance must be non-zero")
            if sym:
                if value < 0:
                    raise ValueError(
                        "symmetric Sketch extrusion distance must be positive"
                    )
                native_distance = distance
                direction = "symmetric"
            elif value < 0:
                native_distance = -distance
                direction = "negative"
            else:
                native_distance = distance
                direction = "positive"

        if self.on is None:
            if distance is Depth.THROUGH_ALL:
                raise ValueError("standalone Sketch requires a finite extrusion distance")
            return StandaloneSketchExtrusionShape(
                self.name,
                self.plane,
                self.origin,
                self.offset,
                tuple(self._profiles),
                native_distance,
                direction,
                tuple(self._operations),
                profile_picks,
                exact_regions,
                self.rotation,
                tuple(self._constraints),
                tuple(self._dimensions),
            )

        return AttachedSketchExtrusionShape(
            self.name,
            self.on,
            self.parent,
            (self.plane, self.origin, self.rotation),
            tuple(self._profiles),
            native_distance,
            direction,
            tuple(self._operations),
            profile_picks,
            exact_regions,
            tuple(self._constraints),
            tuple(self._dimensions),
        )

    def revolve(
        self,
        *,
        axis,
        angle=360,
        sym=False,
    ):
        """Revolve one completed closed Sketch profile around a native axis.

        Parameters:
            axis: World Axis.X/Y/Z or AxisLine. The complete axis line must lie
                in the authored Sketch plane. AxisLine origins may retain
                Parameter/Expression coordinates.
            angle: Positive sweep angle in degrees, up to 360. May be a
                Parameter so the saved SolidCraft design remains editable.
                Defaults to 360.
            sym: When True, split the sweep equally across both sides of the
                profile plane. Defaults to False.

        Use when:
            Create native editable SolidCraft revolve history from one profile,
            such as a rivet, roller, pulley or turned spacer.

        Limits:
            Requires one standalone, unrotated world-plane Sketch with exactly
            one closed profile. A standalone plane offset is supported when a
            coplanar AxisLine is supplied. Explicit Sketch origin/rotation,
            attached/support-face Sketches and topology-selected axes remain
            outside this qualified contract.

        Example:
            with Sketch(name="Rivet profile", plane="XZ") as profile:
                Polygon2D(
                    [(0, 0), (0, 6), (2, 6), (12, 4), (12, 0)],
                    plane="XZ",
                )
            rivet = profile.revolve(axis=Axis.X)

            shifted = profile.revolve(
                axis=AxisLine(Axis.Y, origin=(pin_x, 0, pin_z))
            )
        """
        if not self._closed:
            raise ValueError("leave the Sketch scope before revolving it")
        if self.on is not None:
            raise ValueError("revolve() currently requires a standalone Sketch")
        if self.origin is not None or self.rotation is not None:
            raise ValueError(
                "revolve() currently requires an unrotated world-plane Sketch; "
                "use Sketch offset plus AxisLine for a shifted plane"
            )
        if len(self._profiles) != 1:
            raise ValueError("revolve() currently requires exactly one closed profile")

        plane_normals = {"XY": 2, "XZ": 1, "YZ": 0}
        if self.plane not in plane_normals:
            raise ValueError("revolve requires an XY, XZ or YZ Sketch plane")
        normal = plane_normals[self.plane]
        plane_coordinate = self.offset if self.offset is not None else 0

        if isinstance(axis, AxisLine):
            axis_origin = axis.origin
            axis_direction = axis.direction
            if abs(axis_direction[normal]) > 1e-12:
                raise ValueError("revolve AxisLine direction must lie in the Sketch plane")
            authored_plane = command_value(plane_coordinate)
            authored_axis = command_value(axis_origin[normal])
            symbolic_plane = bool(parameters_in(plane_coordinate))
            symbolic_axis = bool(parameters_in(axis_origin[normal]))
            if symbolic_plane or symbolic_axis:
                coplanar = str(authored_plane) == str(authored_axis)
            else:
                coplanar = isclose(
                    pv(plane_coordinate),
                    pv(axis_origin[normal]),
                    rel_tol=0.0,
                    abs_tol=1e-9,
                )
            if not coplanar:
                raise ValueError("revolve AxisLine origin must lie in the Sketch plane")
            axis_spec = (axis_origin, axis_direction)
        else:
            if not isinstance(axis, Axis) or axis not in (Axis.X, Axis.Y, Axis.Z):
                raise ValueError(
                    "revolve axis must be Axis.X/Y/Z or AxisLine"
                )
            plane_axes = {
                "XY": (Axis.X, Axis.Y),
                "XZ": (Axis.X, Axis.Z),
                "YZ": (Axis.Y, Axis.Z),
            }
            if axis not in plane_axes[self.plane]:
                raise ValueError("revolve axis must lie in the Sketch plane")
            if self.offset is not None:
                raise ValueError(
                    "shifted Sketch revolve requires AxisLine so the native "
                    "axis and plane remain explicitly coplanar"
                )
            axis_spec = axis.value
        if not isinstance(sym, bool):
            raise TypeError("Sketch revolve sym must be True or False")

        sweep = pv(angle)
        if not isfinite(sweep) or sweep <= 0 or sweep > 360:
            raise ValueError("Sketch revolve angle must be above 0 and at most 360 degrees")

        return SketchRevolveShape(
            self.name,
            self.plane,
            self.origin,
            self.offset,
            tuple(self._profiles),
            angle,
            axis_spec,
            "symmetric" if sym else None,
            tuple(self._operations),
            self.rotation,
            tuple(self._constraints),
            tuple(self._dimensions),
        )



__all__ = [
    "Sketch",
    "register_profile",
    "ConnectedProfileShape",
    "OpenSketchChainShape",
    "SketchRectangularPatternShape",
    "SketchMovePointsShape",
    "SketchMirrorShape",
    "StandaloneSketchExtrusionShape",
    "AttachedSketchExtrusionShape",
    "SketchRevolveShape",
]
