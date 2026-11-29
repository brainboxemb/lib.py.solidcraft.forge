"""Own typed body-modifier authoring objects.

Inputs: typed shapes, topology selectors and modifier dimensions.
Outputs: immutable Fillet, Chamfer and Shell frontend history objects.
Lifecycle: Active frontend owner.
"""

from .scalars import _pv
from .selectors import Edges, Faces, _feature_edge_selection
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


def _fillet_shape(shape, radius, *, edges=Edges.VERTICAL):
    _pv(radius)
    return FilletShape(
        shape,
        radius,
        _feature_edge_selection(edges, operation="fillet"),
    )


def _chamfer_shape(
    shape,
    distance,
    *,
    distance2=None,
    flip=False,
    edges=Edges.VERTICAL,
):
    _pv(distance)
    if distance2 is not None:
        _pv(distance2)
    if not isinstance(flip, bool):
        raise TypeError("chamfer flip must be True or False")
    if flip and distance2 is None:
        raise ValueError("chamfer flip requires distance2")
    return ChamferShape(
        shape,
        distance,
        _feature_edge_selection(edges, operation="chamfer"),
        distance2,
        flip,
    )


def _shell_shape(shape, thickness, *, open=Faces.TOP):
    _pv(thickness)
    if isinstance(open, Faces):
        faces = (open,)
    elif isinstance(open, (list, tuple)) and open:
        try:
            faces = tuple(Faces(face) for face in open)
        except ValueError as exc:
            raise ValueError("shell open faces must use Faces values") from exc
    else:
        raise ValueError("shell open must be a Faces value or non-empty sequence")
    return ShellShape(shape, thickness, faces)


__all__ = ["FilletShape", "ChamferShape", "ShellShape"]
