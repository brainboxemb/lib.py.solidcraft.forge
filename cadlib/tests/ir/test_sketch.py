"""OO Sketch/profile authoring -> semantic IR contracts."""
import unittest

from scpf import Parameter, Rectangle2D, RoundedRectangle2D, Sketch, SlotCenterToCenter2D
from scpf.ir import (
    ExtrudeIR,
    RectangleProfileIR,
    RoundedRectangleProfileIR,
    SlotProfileIR,
    normalize_shape,
)


class SketchAuthoringIRTests(unittest.TestCase):
    def test_rectangle_profiles_keep_dimensions_and_offsets(self):
        width = Parameter("width", 40)
        depth = Parameter("depth", 20)
        x = Parameter("x", 7)
        with Sketch(name="Rectangle", plane="XY") as sketch:
            rectangle = Rectangle2D(width, depth)
            sketch.add(rectangle, offset=(x, 3))

        model = normalize_shape(sketch.extrude(8, sym=True))
        self.assertIsInstance(model.root, ExtrudeIR)
        profile = model.root.sketch.profiles[0]
        self.assertIsInstance(profile, RectangleProfileIR)
        self.assertIs(profile.width, width)
        self.assertIs(profile.depth, depth)
        self.assertEqual(profile.center, (x, 3))
        self.assertEqual(model.root.direction, "symmetric")

    def test_rounded_rectangle_and_slot_are_semantic_profiles(self):
        radius = Parameter("radius", 4)
        with Sketch(name="Rounded", plane="XZ") as rounded:
            RoundedRectangle2D(50, 24, radius)
        rounded_model = normalize_shape(rounded.extrude(-6))
        rounded_profile = rounded_model.root.sketch.profiles[0]
        self.assertIsInstance(rounded_profile, RoundedRectangleProfileIR)
        self.assertIs(rounded_profile.radius, radius)

        with Sketch(name="Slot", plane="XY") as slot_sketch:
            SlotCenterToCenter2D((-12, 0), (12, 0), 6)
        slot_model = normalize_shape(slot_sketch.extrude(5))
        slot_profile = slot_model.root.sketch.profiles[0]
        self.assertIsInstance(slot_profile, SlotProfileIR)
        self.assertEqual(slot_profile.construction, "center_to_center")


if __name__ == "__main__":
    unittest.main()
