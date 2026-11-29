"""Explicit public Sketch constraints -> backend-neutral semantic IR."""

import unittest

from scpf import Parameter, Polygon2D, Sketch
from scpf.ir import (
    ExtrudeIR,
    SketchLengthDimensionIR,
    SketchLineIR,
    SketchOrientationConstraintIR,
    SketchRelationsIR,
    normalize_shape,
)


class SketchConstraintIRTests(unittest.TestCase):
    def test_explicit_polygon_relations_keep_semantic_indexes_and_parameters(self):
        width = Parameter("width", 40)
        height = Parameter("height", 20)

        with Sketch(name="Constrained", plane="XY") as sketch:
            outline = Polygon2D(
                ((0, 0), (0, 20), (40, 20), (40, 0)),
                plane="XY",
            )
            left = sketch.segment(outline, 0)
            top = sketch.segment(outline, 1)
            sketch.vertical(left)
            sketch.horizontal(top)
            sketch.length(left, height)
            sketch.length(top, width)

        model = normalize_shape(sketch.extrude(5))
        self.assertIsInstance(model.root, ExtrudeIR)
        relations = model.root.sketch.relations
        self.assertIsInstance(relations, SketchRelationsIR)
        self.assertTrue(relations.authored)
        self.assertEqual(
            relations.lines,
            (
                SketchLineIR(0, 1),
                SketchLineIR(1, 2),
                SketchLineIR(2, 3),
                SketchLineIR(3, 0),
            ),
        )
        self.assertEqual(
            relations.constraints,
            (
                SketchOrientationConstraintIR(0, "vertical"),
                SketchOrientationConstraintIR(1, "horizontal"),
            ),
        )
        self.assertEqual(
            tuple(dimension.line for dimension in relations.dimensions),
            (0, 1),
        )
        self.assertIs(relations.dimensions[0].value, height)
        self.assertIs(relations.dimensions[1].value, width)
        self.assertEqual(relations.coordinate_dimensions, ())
        self.assertEqual(
            [(parameter.name, parameter.roles) for parameter in model.parameters],
            [("height", ("length",)), ("width", ("length",))],
        )

        rendered = repr(relations).lower()
        for backend_identity in ("replay", "command", "uid", "$sketch"):
            self.assertNotIn(backend_identity, rendered)


if __name__ == "__main__":
    unittest.main()
