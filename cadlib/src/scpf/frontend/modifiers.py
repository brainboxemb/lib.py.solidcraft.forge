"""Typed frontend body-modifier authoring objects."""

from .shape import TypedShape


class FilletShape(TypedShape):
    def __init__(self, source, radius, edges):
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "radius", radius)
        object.__setattr__(self, "edges", edges)
        super().__init__("fillet", (source, radius, edges))


class ChamferShape(TypedShape):
    def __init__(self, source, distance, edges, distance2=None, flip=False):
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "distance", distance)
        object.__setattr__(self, "edges", edges)
        object.__setattr__(self, "distance2", distance2)
        object.__setattr__(self, "flip", flip)
        super().__init__(
            "chamfer",
            (source, distance, edges, distance2, flip),
        )


class ShellShape(TypedShape):
    def __init__(self, source, thickness, open_faces):
        open_faces = tuple(open_faces)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "thickness", thickness)
        object.__setattr__(self, "open_faces", open_faces)
        super().__init__("shell", (source, thickness, open_faces))


__all__ = ["FilletShape", "ChamferShape", "ShellShape"]
