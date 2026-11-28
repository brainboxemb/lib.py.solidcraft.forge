"""Typed frontend feature-pattern authoring objects."""

from .shape import TypedShape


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


__all__ = ["RectangularPatternShape", "CircularPatternShape"]
