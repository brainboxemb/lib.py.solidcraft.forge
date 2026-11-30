"""Own backend-neutral axis-aligned bounds and anchor resolution.

Inputs: symbolic-safe axis spans/half-extents, XYZ points and semantic anchor
direction vectors.
Outputs: resolved centers, minimum corners and principal-axis base points.
Lifecycle: Active shared geometry value owner; frontend Shape and backend/native
concepts are deliberately out of scope.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


_AXIS_INDEX = {"X": 0, "Y": 1, "Z": 2}


@dataclass(frozen=True)
class _AxisAlignedBounds:
    """Immutable symbolic-safe axis-aligned primitive bounds.

    Full spans preserve authored dimensions for corner/base placement while
    half-extents own centre resolution. A None axis is intentionally
    unavailable rather than an invented bound.
    """

    spans: tuple[Any | None, Any | None, Any | None]
    half_extents: tuple[Any | None, Any | None, Any | None]

    def __post_init__(self):
        if len(self.spans) != 3 or len(self.half_extents) != 3:
            raise ValueError("axis-aligned bounds require XYZ values")
        if any(
            (span is None) != (half_extent is None)
            for span, half_extent in zip(self.spans, self.half_extents)
        ):
            raise ValueError("span and half-extent availability must match")

    @staticmethod
    def _dim_add(left, right):
        if left == 0:
            return right
        if right == 0:
            return left
        return left + right

    @staticmethod
    def _axis_name(axis) -> str:
        value = getattr(axis, "value", axis)
        if value not in _AXIS_INDEX:
            raise ValueError("axis must be X, Y or Z")
        return value

    @staticmethod
    def _anchor_vector(anchor) -> tuple[int, int, int]:
        value = getattr(anchor, "vector", anchor)
        if (
            not isinstance(value, (tuple, list))
            or len(value) != 3
            or any(
                isinstance(side, bool)
                or not isinstance(side, int)
                or side not in (-1, 0, 1)
                for side in value
            )
        ):
            raise ValueError("anchor must be one XYZ direction vector")
        return tuple(value)

    @classmethod
    def from_spans(cls, spans):
        spans = tuple(spans)
        if len(spans) != 3:
            raise ValueError("axis-aligned bounds require XYZ spans")
        return cls(
            spans,
            tuple(None if value is None else value / 2 for value in spans),
        )

    @classmethod
    def box(cls, length, width, height):
        return cls.from_spans((length, width, height))

    @classmethod
    def sphere(cls, radius):
        return cls(
            (radius * 2, radius * 2, radius * 2),
            (radius, radius, radius),
        )

    @classmethod
    def torus(cls, major_radius, minor_radius):
        """Return world bounds for a Z-axis torus."""
        radial = major_radius + minor_radius
        return cls(
            (radial * 2, radial * 2, minor_radius * 2),
            (radial, radial, minor_radius),
        )

    @classmethod
    def cylinder(cls, height, diameter, axis):
        axis = cls._axis_name(axis)
        spans = {
            "X": (height, diameter, diameter),
            "Y": (diameter, height, diameter),
            "Z": (diameter, diameter, height),
        }[axis]
        return cls.from_spans(spans)

    @classmethod
    def axial(cls, height, axis):
        index = _AXIS_INDEX[cls._axis_name(axis)]
        spans = [None, None, None]
        spans[index] = height
        return cls.from_spans(spans)

    def center_at(self, point, anchor):
        point = tuple(point)
        vector = self._anchor_vector(anchor)
        if len(point) != 3:
            raise ValueError("anchor placement point must contain XYZ coordinates")

        result = []
        for coordinate, half_extent, side in zip(
            point,
            self.half_extents,
            vector,
        ):
            if side == 0:
                result.append(coordinate)
                continue
            if half_extent is None:
                raise ValueError(
                    "anchor selects an axis whose bounds are intentionally unavailable"
                )
            result.append(
                self._dim_add(
                    coordinate,
                    half_extent if side < 0 else -half_extent,
                )
            )
        return tuple(result)

    def minimum_corner_at(self, point, anchor):
        point = tuple(point)
        vector = self._anchor_vector(anchor)
        if len(point) != 3:
            raise ValueError("anchor placement point must contain XYZ coordinates")

        corner = []
        for coordinate, span, half_extent, side in zip(
            point,
            self.spans,
            self.half_extents,
            vector,
        ):
            if span is None or half_extent is None:
                raise ValueError("minimum corner requires complete XYZ bounds")
            if side < 0:
                corner.append(coordinate)
            elif side > 0:
                corner.append(self._dim_add(coordinate, -span))
            else:
                corner.append(self._dim_add(coordinate, -half_extent))
        return tuple(corner)

    def axis_base_at(self, point, anchor, axis):
        axis = self._axis_name(axis)
        index = _AXIS_INDEX[axis]
        point = tuple(point)
        vector = self._anchor_vector(anchor)
        center = list(self.center_at(point, vector))

        span = self.spans[index]
        half_extent = self.half_extents[index]
        if span is None or half_extent is None:
            raise ValueError(f"{axis} bounds are unavailable")

        axial_side = vector[index]
        if axial_side < 0:
            center[index] = point[index]
        elif axial_side > 0:
            center[index] = self._dim_add(point[index], -span)
        else:
            center[index] = self._dim_add(point[index], -half_extent)
        return tuple(center)


# Historical helper names remain compatibility adapters only. Active frontend
# and semantic backends use _AxisAlignedBounds directly.
def _box_corner_from_anchor(length, width, height, point, anchor):
    """Compatibility adapter for historical Box corner callers."""
    return _AxisAlignedBounds.box(
        length,
        width,
        height,
    ).minimum_corner_at(point, anchor)


def _primitive_center_from_anchor(extents, point, anchor):
    """Compatibility adapter for historical primitive-center callers."""
    return _AxisAlignedBounds.from_spans(extents).center_at(point, anchor)


def _cylinder_base_from_anchor(height, diameter, axis, point, anchor):
    """Compatibility adapter for historical Cylinder base callers."""
    return _AxisAlignedBounds.cylinder(
        height,
        diameter,
        axis,
    ).axis_base_at(point, anchor, axis)


def _cone_base_from_anchor(height, axis, point, anchor):
    """Compatibility adapter for historical Cone base callers."""
    vector = _AxisAlignedBounds._anchor_vector(anchor)
    axis = _AxisAlignedBounds._axis_name(axis)
    index = _AXIS_INDEX[axis]
    if any(side != 0 for i, side in enumerate(vector) if i != index):
        raise ValueError(
            "Cone anchor must be CENTER or an axial end for the selected axis"
        )
    return _AxisAlignedBounds.axial(
        height,
        axis,
    ).axis_base_at(point, vector, axis)


def _sphere_center_from_anchor(radius, point, anchor):
    """Compatibility adapter for historical Sphere center callers."""
    return _AxisAlignedBounds.sphere(radius).center_at(point, anchor)


__all__ = []
