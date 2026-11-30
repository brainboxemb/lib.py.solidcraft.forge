"""Own public primitive constructors and typed primitive domain objects.

Inputs: dimensions, axes, anchors and symbolic scalar authoring values.
Outputs: immutable primitive objects plus hollow-shape convenience history.
Lifecycle: Active frontend owner; primitive placement math must stay typed and backend-neutral.
"""

from math import isfinite

from ..bounds import _AxisAlignedBounds
from .scalars import _pv, half
from .selectors import Anchor, Axis, Faces, _direction_selector
from .shape import Shape


class Primitive(Shape):
    """Typed reusable primitive Shape with backend-neutral bounds behavior."""

    def _alignment_center(self):
        return self._center_at((0, 0, 0))

    def _center_at(self, point):
        return self._bounds.center_at(point, self.anchor.vector)

    def _with_anchor(self, anchor):
        raise NotImplementedError

    def _place_at_coordinates(self, x, y, z, anchor):
        raise NotImplementedError


class BoxPrimitive(Primitive):
    def __init__(self, length, width, thickness, anchor):
        selector = _direction_selector(anchor)
        object.__setattr__(self, "length", length)
        object.__setattr__(self, "width", width)
        object.__setattr__(self, "thickness", thickness)
        object.__setattr__(
            self,
            "_bounds",
            _AxisAlignedBounds.box(length, width, thickness),
        )
        object.__setattr__(self, "anchor", selector)
        super().__init__()

    def _corner_at(self, point):
        return self._bounds.minimum_corner_at(point, self.anchor.vector)

    def _with_anchor(self, anchor):
        return BoxPrimitive(self.length, self.width, self.thickness, anchor)

    def _place_at_coordinates(self, x, y, z, anchor):
        selector = _direction_selector(anchor)
        from .placement import PlacedBoxShape
        return PlacedBoxShape(self, (x, y, z), selector)


class SpherePrimitive(Primitive):
    def __init__(self, radius, anchor):
        selector = _direction_selector(anchor)
        object.__setattr__(self, "radius", radius)
        object.__setattr__(self, "_bounds", _AxisAlignedBounds.sphere(radius))
        object.__setattr__(self, "anchor", selector)
        super().__init__()

    def _with_anchor(self, anchor):
        return SpherePrimitive(self.radius, anchor)

    def _place_at_coordinates(self, x, y, z, anchor):
        placed = self._with_anchor(anchor)
        from .placement import TranslationShape
        return TranslationShape(placed, (x, y, z))


class TorusPrimitive(Primitive):
    """Typed Z-axis torus with world-cardinal anchor bounds."""

    def __init__(self, *, major_radius, minor_radius, anchor):
        selector = _direction_selector(anchor)
        object.__setattr__(self, "major_radius", major_radius)
        object.__setattr__(self, "minor_radius", minor_radius)
        object.__setattr__(
            self,
            "_bounds",
            _AxisAlignedBounds.torus(major_radius, minor_radius),
        )
        object.__setattr__(self, "anchor", selector)
        super().__init__()

    def _with_anchor(self, anchor):
        return TorusPrimitive(
            major_radius=self.major_radius,
            minor_radius=self.minor_radius,
            anchor=anchor,
        )

    def _place_at_coordinates(self, x, y, z, anchor):
        placed = self._with_anchor(anchor)
        from .placement import TranslationShape
        return TranslationShape(placed, (x, y, z))


class CylinderPrimitive(Primitive):
    def __init__(self, *, diameter, height, axis, anchor):
        try:
            axis = Axis(axis)
        except ValueError as exc:
            raise ValueError(
                "Cylinder axis must be Axis.X, Axis.Y or Axis.Z"
            ) from exc
        selector = _direction_selector(anchor)
        object.__setattr__(self, "diameter", diameter)
        object.__setattr__(self, "height", height)
        object.__setattr__(self, "axis", axis)
        object.__setattr__(
            self,
            "_bounds",
            _AxisAlignedBounds.cylinder(height, diameter, axis.value),
        )
        object.__setattr__(self, "anchor", selector)
        super().__init__()

    def _base_at(self, point):
        return self._bounds.axis_base_at(
            point,
            self.anchor.vector,
            self.axis.value,
        )

    def _with_anchor(self, anchor):
        return CylinderPrimitive(
            diameter=self.diameter,
            height=self.height,
            axis=self.axis,
            anchor=anchor,
        )

    def _place_at_coordinates(self, x, y, z, anchor):
        placed = self._with_anchor(anchor)
        from .placement import PlacedShape
        return PlacedShape(placed, (x, y, z))


class ConePrimitive(Primitive):
    def __init__(self, *, diameter, top_diameter, height, axis, anchor):
        try:
            axis = Axis(axis)
        except ValueError as exc:
            raise ValueError(
                "Cone axis must be Axis.X, Axis.Y or Axis.Z"
            ) from exc
        selector = _direction_selector(anchor)
        index = {Axis.X: 0, Axis.Y: 1, Axis.Z: 2}[axis]
        if any(
            side != 0
            for i, side in enumerate(selector.vector)
            if i != index
        ):
            raise ValueError(
                "Cone anchor must be CENTER or an axial end for the selected axis"
            )
        object.__setattr__(self, "diameter", diameter)
        object.__setattr__(self, "top_diameter", top_diameter)
        object.__setattr__(self, "height", height)
        object.__setattr__(self, "axis", axis)
        object.__setattr__(
            self,
            "_bounds",
            _AxisAlignedBounds.axial(height, axis.value),
        )
        object.__setattr__(self, "anchor", selector)
        super().__init__()

    def _base_at(self, point):
        return self._bounds.axis_base_at(
            point,
            self.anchor.vector,
            self.axis.value,
        )

    def _with_anchor(self, anchor):
        return ConePrimitive(
            diameter=self.diameter,
            top_diameter=self.top_diameter,
            height=self.height,
            axis=self.axis,
            anchor=anchor,
        )

    def _place_at_coordinates(self, x, y, z, anchor):
        placed = self._with_anchor(anchor)
        from .placement import PlacedShape
        return PlacedShape(placed, (x, y, z))


def Box(length, width, thickness, *, anchor=Anchor.CENTER):
    """Create a native rectangular solid around a declared anchor datum.

    Parameters:
        length: Box size along X, in mm.
        width: Box size along Y, in mm.
        thickness: Box size along Z, in mm.
        anchor: Box datum placed at model coordinate (0, 0, 0) before later placement. Defaults to Anchor.CENTER.

    Use when:
        Model a simple rectangular part directly without introducing a Sketch.

    Limits:
        The default anchor is CENTER, so an unplaced Box is centred around the
        model origin in X, Y and Z. Use anchor=BOTTOM for a box whose bottom
        face centre is at Z=0. Use at() for later placement.

    Example:
        Box(80, 50, 12, anchor=Anchor.BOTTOM)
    """
    return BoxPrimitive(length, width, thickness, anchor)


def Sphere(radius, *, anchor=Anchor.CENTER):
    """Create a sphere centred on the origin unless another anchor is given.

    Parameters:
        radius: Sphere radius in mm.
        anchor: Sphere datum placed at model coordinate (0, 0, 0) before later placement. Defaults to Anchor.CENTER.

    Use when:
        Model a spherical primitive, optionally with a tangent-point anchor.

    Limits:
        Cardinal anchors select points on the sphere's world-aligned bounds.
        Sphere has no separate orientation axis; use at() for placement.

    Example:
        Sphere(12, anchor=Anchor.BOTTOM)
    """
    return SpherePrimitive(radius, anchor)


def Torus(*, major, minor, anchor=Anchor.CENTER):
    """Create a native round-section ring around the world Z axis.

    Parameters:
        major: Radius from the torus center to the middle of its round section.
        minor: Radius of the round section; must be smaller than major.
        anchor: World-cardinal torus datum placed at the model origin before
            later placement. Defaults to Anchor.CENTER.

    The native SolidCraft torus is always oriented around Z. Use at() or move()
    for placement; this contract intentionally exposes no invented axis option.
    """
    _require_positive_current(major, "Torus major radius")
    _require_positive_current(minor, "Torus minor radius")
    if _pv(minor) >= _pv(major):
        raise ValueError("Torus minor radius must be smaller than major radius")
    return TorusPrimitive(
        major_radius=major,
        minor_radius=minor,
        anchor=anchor,
    )


def Cylinder(*, d, h, axis=Axis.Z, anchor=Anchor.CENTER):
    """Create a cylindrical solid centred around the origin by default.

    Parameters:
        d: Cylinder diameter in mm.
        h: Cylinder length along the selected axis, in mm.
        axis: Cylinder axis. Use Axis.X, Axis.Y or Axis.Z. Defaults to Axis.Z.
        anchor: Cylinder datum placed at model coordinate (0, 0, 0) before later placement. Defaults to Anchor.CENTER.

    Use when:
        Model a cylinder along Axis.X, Axis.Y or Axis.Z. Use BOTTOM for a
        Z-axis base, LEFT for an X-axis base or FRONT for a Y-axis base.

    Limits:
        Anchors refer to world XYZ bounds after choosing the cylinder axis.
        at() places the selected anchor at the requested coordinate.

    Example:
        Cylinder(d=8, h=20, axis=Axis.X, anchor=Anchor.LEFT)
    """
    return CylinderPrimitive(
        diameter=d,
        height=h,
        axis=axis,
        anchor=anchor,
    )


def Tube(*, d, wall, h, axis=Axis.Z, anchor=Anchor.CENTER):
    """Create a straight round tube through one native Shell history feature.

    Parameters:
        d: Outer tube diameter in mm.
        wall: Positive radial wall thickness in mm; must be below half d.
        h: Tube length along the selected axis, in mm.
        axis: Tube axis. Use Axis.X, Axis.Y or Axis.Z. Defaults to Axis.Z.
        anchor: Outer-cylinder datum placed at the model origin before later
            placement. Defaults to Anchor.CENTER.

    The authored result is a Cylinder followed by one Shell with both axial
    end faces open. No separate Tube IR or backend-specific primitive exists.
    """
    _require_positive_current(d, "Tube diameter")
    _require_positive_current(wall, "Tube wall")
    _require_positive_current(h, "Tube height")
    if 2 * _pv(wall) >= _pv(d):
        raise ValueError("Tube wall must be below half the outer diameter")

    body = Cylinder(d=d, h=h, axis=axis, anchor=anchor)
    open_faces = {
        Axis.X: (Faces.LEFT, Faces.RIGHT),
        Axis.Y: (Faces.FRONT, Faces.BACK),
        Axis.Z: (Faces.BOTTOM, Faces.TOP),
    }[body.axis]
    return body.shell(wall, open=open_faces)


def RectTube(width, depth, wall, h, *, anchor=Anchor.CENTER):
    """Create a straight sharp-corner rectangular tube with native Shell.

    Parameters:
        width: Outer size along X, in mm.
        depth: Outer size along Y, in mm.
        wall: Positive wall thickness; must be below half width and depth.
        h: Tube height along Z, in mm.
        anchor: Outer-Box datum placed at the model origin before later
            placement. Defaults to Anchor.CENTER.

    This slice intentionally has no corner-radius option. The outer geometry is
    one sharp Box and the inner geometry is owned by SolidCraft's native Shell.
    """
    _require_positive_current(width, "RectTube width")
    _require_positive_current(depth, "RectTube depth")
    _require_positive_current(wall, "RectTube wall")
    _require_positive_current(h, "RectTube height")
    if 2 * _pv(wall) >= _pv(width):
        raise ValueError("RectTube wall must be below half the outer width")
    if 2 * _pv(wall) >= _pv(depth):
        raise ValueError("RectTube wall must be below half the outer depth")

    return Box(width, depth, h, anchor=anchor).shell(
        wall,
        open=(Faces.BOTTOM, Faces.TOP),
    )


def OvalTube(width, depth, wall, h, *, anchor=Anchor.CENTER):
    """Create a true elliptical hollow section with native Shell wall thickness.

    Parameters:
        width: Full outer major-axis size along X, in mm.
        depth: Full outer minor-axis size along Y, in mm.
        wall: Positive constant-distance wall thickness in mm.
        h: Tube height along Z, in mm.
        anchor: Outer bounding datum placed at the model origin before later
            assembly placement. Defaults to Anchor.CENTER.

    The authored result is one native ellipse Sketch, one Extrude and one Shell.
    width must be at least depth. wall must remain below the outer ellipse's
    minimum radius of curvature so the inward offset remains well-defined.
    """
    _require_positive_current(width, "OvalTube width")
    _require_positive_current(depth, "OvalTube depth")
    _require_positive_current(wall, "OvalTube wall")
    _require_positive_current(h, "OvalTube height")
    if _pv(width) < _pv(depth):
        raise ValueError("OvalTube width must be at least depth")

    min_radius = (_pv(depth) * _pv(depth)) / (2 * _pv(width))
    if _pv(wall) >= min_radius:
        raise ValueError(
            "OvalTube wall must be below the ellipse minimum radius of curvature"
        )

    selector = _direction_selector(anchor)
    center_x = -selector.vector[0] * half(width)
    center_y = -selector.vector[1] * half(depth)
    plane_offset = -(selector.vector[2] + 1) * half(h)

    from .profiles import Ellipse2D
    from .sketch import Sketch

    with Sketch(
        name="Oval tube profile",
        plane="XY",
        offset=plane_offset,
    ) as sketch:
        profile = Ellipse2D(width, depth)
        sketch.add(profile, offset=(center_x, center_y))

    return sketch.extrude(h).shell(
        wall,
        open=(Faces.BOTTOM, Faces.TOP),
    )


def Cone(*, d, top_d=0, h, axis=Axis.Z, anchor=Anchor.CENTER):
    """Create a native cone or tapered cylinder (frustum).

    Parameters:
        d: Diameter at the base end, in mm.
        top_d: Diameter at the other end, in mm. Defaults to 0 for a full cone.
        h: Length along the selected axis, in mm.
        axis: Cone axis. Use Axis.X, Axis.Y or Axis.Z. Defaults to Axis.Z.
        anchor: CENTER or one of the two axial end datums.

    Use when:
        Model a cone, tapered pin or lightly conical cylinder directly with
        SolidCraft's native solid.cone feature.

    Limits:
        Because the two end radii may differ, transverse tangent anchors are
        intentionally not exposed. Use CENTER or the selected axis' two end
        anchors: LEFT/RIGHT for X, FRONT/BACK for Y, BOTTOM/TOP for Z.

    Example:
        Cone(d=20, top_d=20.2, h=20, anchor=Anchor.BOTTOM)
    """
    return ConePrimitive(
        diameter=d,
        top_diameter=top_d,
        height=h,
        axis=axis,
        anchor=anchor,
    )


def _require_positive_current(value, label):
    """Validate one authored CAD dimension without baking its symbolic value."""
    current = _pv(value)
    if not isfinite(current) or current <= 0:
        raise ValueError(f"{label} must be a positive finite CAD dimension")
