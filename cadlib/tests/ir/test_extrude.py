"""OO Sketch.extrude authoring -> semantic IR contracts."""
import unittest

from scpf import Circle2D, Parameter, Rectangle2D, Sketch
from scpf.ir import CircleProfileIR, ExtrudeIR, PlaneIR, RegionIR, SketchIR, normalize_shape


class ExtrudeAuthoringIRTests(unittest.TestCase):
    def test_circle_extrude_is_sketch_region_and_extent_ir(self):
        diameter = Parameter("diameter", 20)
        height = Parameter("height", 30)
        with Sketch(name="Profile", plane="XY") as sketch:
            Circle2D(d=diameter)

        model = normalize_shape(sketch.extrude(-height))
        self.assertIsInstance(model.root, ExtrudeIR)
        self.assertIsInstance(model.root.sketch, SketchIR)
        self.assertEqual(
            model.root.sketch.plane,
            PlaneIR(orientation="XY", origin=(0, 0, 0)),
        )
        self.assertIsInstance(model.root.sketch.profiles[0], CircleProfileIR)
        self.assertIs(model.root.sketch.profiles[0].diameter, diameter)
        self.assertEqual(model.root.regions, (RegionIR(outer=0),))
        self.assertEqual(model.root.direction, "negative")
        self.assertEqual(
            {parameter.name for parameter in model.parameters},
            {"diameter", "height"},
        )

    def test_rectangle_extrude_direction_is_semantic(self):
        for distance, sym, expected in ((5, False, "positive"), (-5, False, "negative"), (5, True, "symmetric")):
            with self.subTest(direction=expected):
                with Sketch(name="Profile", plane="XY") as sketch:
                    Rectangle2D(20, 12)
                model = normalize_shape(sketch.extrude(distance, sym=sym))
                self.assertIsInstance(model.root, ExtrudeIR)
                self.assertEqual(model.root.direction, expected)


if __name__ == "__main__":
    unittest.main()
