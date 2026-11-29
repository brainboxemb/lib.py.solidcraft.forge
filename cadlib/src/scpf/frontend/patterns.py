"""Own typed feature-pattern authoring objects.

Inputs: authored feature references, axes/directions, counts and spacing/angles.
Outputs: immutable rectangular and circular pattern frontend history.
Lifecycle: Active frontend owner.
"""

from math import isfinite

from .scalars import Expression, Parameter, _pv
from .selectors import Axis, AxisLine, _pattern_direction
from .shape import Shape, TypedShape, _shape_contains


class RectangularPatternShape(TypedShape):
    def __init__(
        self,
        source,
        features,
        direction1,
        count1,
        spacing1,
        direction2,
        count2,
        spacing2,
        alignment1,
        alignment2,
        reversed1,
        reversed2,
    ):
        features = tuple(features)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "features", features)
        object.__setattr__(self, "direction1", direction1)
        object.__setattr__(self, "count1", count1)
        object.__setattr__(self, "spacing1", spacing1)
        object.__setattr__(self, "direction2", direction2)
        object.__setattr__(self, "count2", count2)
        object.__setattr__(self, "spacing2", spacing2)
        object.__setattr__(self, "alignment1", alignment1)
        object.__setattr__(self, "alignment2", alignment2)
        object.__setattr__(self, "reversed1", reversed1)
        object.__setattr__(self, "reversed2", reversed2)
        super().__init__(
            "rectangular_pattern",
            (
                source,
                features,
                direction1,
                count1,
                spacing1,
                direction2,
                count2,
                spacing2,
                alignment1,
                alignment2,
                reversed1,
                reversed2,
            ),
        )


class CircularPatternShape(TypedShape):
    def __init__(
        self,
        source,
        features,
        axis,
        count,
        angle,
        alignment,
        reversed,
    ):
        features = tuple(features)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "features", features)
        object.__setattr__(self, "axis", axis)
        object.__setattr__(self, "count", count)
        object.__setattr__(self, "angle", angle)
        object.__setattr__(self, "alignment", alignment)
        object.__setattr__(self, "reversed", reversed)
        super().__init__(
            "circular_pattern",
            (source, features, axis, count, angle, alignment, reversed),
        )


def _pattern_count(value, label):
    if isinstance(value, Parameter):
        numeric = value.value
        if numeric < 1 or not float(numeric).is_integer():
            raise ValueError(f"{label} must currently evaluate to a positive integer")
        return value
    if isinstance(value, Expression):
        raise TypeError(
            f"{label} expressions are not supported yet; use a direct model "
            "parameter or a fixed integer"
        )
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{label} must be a positive integer or direct Parameter")
    return value


def _pattern_angle(value, label):
    if value is None:
        return None
    if isinstance(value, Parameter):
        numeric = value.value
    elif isinstance(value, Expression):
        raise TypeError(
            f"{label} expressions are not supported yet; use a direct model "
            "parameter or a fixed number of degrees"
        )
    elif isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a number of degrees or direct Parameter")
    else:
        numeric = value
    if not isfinite(numeric) or not 0 < numeric <= 360:
        raise ValueError(f"{label} must be above 0 and at most 360 degrees")
    return value


def _circular_pattern_axis(axis, origin):
    if isinstance(axis, AxisLine):
        if origin is not None:
            raise ValueError(
                "circular_pattern origin must be omitted when axis is AxisLine"
            )
        return (axis.origin, axis.direction)

    try:
        principal = Axis(axis)
    except (TypeError, ValueError):
        principal = None
    if principal is not None and origin is None:
        return principal.value

    direction = _pattern_direction(axis, "circular_pattern axis")
    if origin is None:
        origin = (0, 0, 0)
    if not isinstance(origin, (tuple, list)) or len(origin) != 3:
        raise ValueError("circular_pattern origin must be an XYZ point")
    for coordinate in origin:
        if isinstance(coordinate, bool) or not isfinite(_pv(coordinate)):
            raise ValueError(
                "circular_pattern origin must contain finite numeric dimensions"
            )
    return (tuple(origin), direction)


def _feature_pattern_sources(root, feature, operation):
    if isinstance(feature, Shape):
        sources = (feature,)
    elif isinstance(feature, (tuple, list)) and feature:
        if not all(isinstance(item, Shape) for item in feature):
            raise TypeError(f"{operation} feature list must contain Shapes")
        sources = tuple(feature)
    else:
        raise TypeError(f"{operation} requires a source feature Shape")

    if any(not _shape_contains(root, source) for source in sources):
        raise ValueError(
            f"{operation} source feature must already be applied to this Shape"
        )
    return sources


def _rectangular_pattern_shape(
    shape,
    feature,
    *,
    count,
    spacing,
    direction=Axis.X,
    count2=None,
    spacing2=None,
    direction2=Axis.Y,
    alignment="right",
    alignment2="right",
    reversed=False,
    reversed2=False,
):
    sources = _feature_pattern_sources(shape, feature, "rectangular_pattern")
    count = _pattern_count(count, "rectangular_pattern count")
    if _pv(spacing) <= 0:
        raise ValueError("rectangular_pattern spacing must be positive")
    dir1 = _pattern_direction(direction, "rectangular_pattern direction")

    second_requested = count2 is not None or spacing2 is not None
    if second_requested and (count2 is None or spacing2 is None):
        raise ValueError(
            "rectangular_pattern second direction requires count2 and spacing2"
        )
    if second_requested:
        count2 = _pattern_count(count2, "rectangular_pattern count2")
        if _pv(spacing2) <= 0:
            raise ValueError("rectangular_pattern spacing2 must be positive")
        dir2 = _pattern_direction(direction2, "rectangular_pattern direction2")
    else:
        count2 = spacing2 = dir2 = None

    if alignment not in ("left", "center", "right"):
        raise ValueError("rectangular_pattern alignment must be left, center or right")
    if second_requested and alignment2 not in ("left", "center", "right"):
        raise ValueError("rectangular_pattern alignment2 must be left, center or right")
    if not isinstance(reversed, bool) or not isinstance(reversed2, bool):
        raise TypeError("rectangular_pattern reversed flags must be bool")

    return RectangularPatternShape(
        shape,
        sources,
        dir1,
        count,
        spacing,
        dir2,
        count2,
        spacing2,
        alignment,
        alignment2,
        reversed,
        reversed2,
    )


def _circular_pattern_shape(
    shape,
    feature,
    *,
    count,
    axis=Axis.Z,
    angle=None,
    origin=None,
    alignment="right",
    reversed=False,
):
    sources = _feature_pattern_sources(shape, feature, "circular_pattern")
    count = _pattern_count(count, "circular_pattern count")
    axis_spec = _circular_pattern_axis(axis, origin)
    angle = _pattern_angle(angle, "circular_pattern angle")
    if alignment not in ("left", "center", "right"):
        raise ValueError("circular_pattern alignment must be left, center or right")
    if not isinstance(reversed, bool):
        raise TypeError("circular_pattern reversed must be bool")
    return CircularPatternShape(
        shape,
        sources,
        axis_spec,
        count,
        angle,
        alignment,
        reversed,
    )


__all__ = ["RectangularPatternShape", "CircularPatternShape"]
