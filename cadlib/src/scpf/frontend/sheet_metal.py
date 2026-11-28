"""Typed frontend sheet-metal history objects."""

from .shape import TypedShape


class SheetBaseShape(TypedShape):
    """Create sheet material from one completed standalone Sketch."""

    def __init__(
        self,
        sketch_name,
        plane,
        origin,
        plane_offset,
        profiles,
        operations,
        thickness,
        bend_radius,
        k_factor,
        rule_name,
    ):
        profiles = tuple(profiles)
        operations = tuple(operations)
        object.__setattr__(self, "sketch_name", sketch_name)
        object.__setattr__(self, "plane", plane)
        object.__setattr__(self, "origin", origin)
        object.__setattr__(self, "plane_offset", plane_offset)
        object.__setattr__(self, "profiles", profiles)
        object.__setattr__(self, "operations", operations)
        object.__setattr__(self, "thickness", thickness)
        object.__setattr__(self, "bend_radius", bend_radius)
        object.__setattr__(self, "k_factor", k_factor)
        object.__setattr__(self, "rule_name", rule_name)
        super().__init__(
            "sheet_base",
            (
                sketch_name,
                plane,
                origin,
                plane_offset,
                profiles,
                operations,
                thickness,
                bend_radius,
                k_factor,
                rule_name,
            ),
        )


class SheetContourFlangeShape(TypedShape):
    def __init__(
        self, contour, distance, thickness, bend_radius, k_factor,
        rule_name, flip, reverse,
    ):
        object.__setattr__(self, "contour", contour)
        object.__setattr__(self, "distance", distance)
        object.__setattr__(self, "thickness", thickness)
        object.__setattr__(self, "bend_radius", bend_radius)
        object.__setattr__(self, "k_factor", k_factor)
        object.__setattr__(self, "rule_name", rule_name)
        object.__setattr__(self, "flip", flip)
        object.__setattr__(self, "reverse", reverse)
        super().__init__(
            "sheet_contour_flange",
            (
                contour, distance, thickness, bend_radius, k_factor,
                rule_name, flip, reverse,
            ),
        )


class SheetEdgeFlangeShape(TypedShape):
    def __init__(
        self, source, edges, height, angle, height_from, position, flip,
    ):
        edges = tuple(edges)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "edges", edges)
        object.__setattr__(self, "height", height)
        object.__setattr__(self, "angle", angle)
        object.__setattr__(self, "height_from", height_from)
        object.__setattr__(self, "position", position)
        object.__setattr__(self, "flip", flip)
        super().__init__(
            "sheet_edge_flange",
            (source, edges, height, angle, height_from, position, flip),
        )


class SheetPerforateShape(TypedShape):
    def __init__(self, source, diameter, pitch, margin, pattern):
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "diameter", diameter)
        object.__setattr__(self, "pitch", pitch)
        object.__setattr__(self, "margin", margin)
        object.__setattr__(self, "pattern", pattern)
        super().__init__(
            "sheet_perforate",
            (source, diameter, pitch, margin, pattern),
        )


class SheetPathFlangeShape(TypedShape):
    def __init__(self, source, edge, path, radius):
        edge = tuple(edge)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "edge", edge)
        object.__setattr__(self, "path", path)
        object.__setattr__(self, "radius", radius)
        super().__init__("sheet_path_flange", (source, edge, path, radius))


class SheetHemShape(TypedShape):
    def __init__(self, source, edges, length, gap, flip):
        edges = tuple(edges)
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "edges", edges)
        object.__setattr__(self, "length", length)
        object.__setattr__(self, "gap", gap)
        object.__setattr__(self, "flip", flip)
        super().__init__("sheet_hem", (source, edges, length, gap, flip))


class SheetFoldShape(TypedShape):
    def __init__(self, source, line, angle, fixed, position, flip):
        object.__setattr__(self, "source", source)
        object.__setattr__(self, "line", line)
        object.__setattr__(self, "angle", angle)
        object.__setattr__(self, "fixed", fixed)
        object.__setattr__(self, "position", position)
        object.__setattr__(self, "flip", flip)
        super().__init__(
            "sheet_fold",
            (source, line, angle, fixed, position, flip),
        )


__all__ = [
    "SheetBaseShape",
    "SheetContourFlangeShape",
    "SheetEdgeFlangeShape",
    "SheetPerforateShape",
    "SheetPathFlangeShape",
    "SheetHemShape",
    "SheetFoldShape",
]
