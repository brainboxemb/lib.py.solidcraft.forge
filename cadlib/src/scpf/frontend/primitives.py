"""Own public primitive constructors and typed primitive domain objects.

Inputs: dimensions, axes, anchors and symbolic scalar authoring values.
Outputs: immutable Box, Sphere, Cylinder and Cone frontend objects.
Lifecycle: Active frontend owner; primitive placement math must stay typed and backend-neutral.
"""

from dataclasses import FrozenInstanceError

from ..bounds import _AxisAlignedBounds
from .selectors import Anchor, Axis, _direction_selector
from .shape import TypedShape


class Primitive(TypedShape):
    """Typed reusable primitive Shape.

    Named attributes and primitive methods are the frontend semantic contract.
    Shape.kind/data remain a compatibility snapshot for legacy compiler paths.
    """

    def __setattr__(self, name, value):
        raise FrozenInstanceError(f"cannot assign to field {name!r}")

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
        super().__init__("box", (length, width, thickness, selector))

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
        super().__init__("sphere", (radius, selector))

    def _with_anchor(self, anchor):
        return SpherePrimitive(self.radius, anchor)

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
        super().__init__(
            "cylinder",
            (height, diameter, axis.value, selector),
        )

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
        super().__init__(
            "cone",
            (height, diameter, top_diameter, axis.value, selector),
        )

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
