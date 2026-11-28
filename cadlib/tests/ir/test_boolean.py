"""OO Boolean authoring -> semantic IR contracts."""
import unittest

from scpf import Anchor, Box, Cylinder, Parameter, Sphere
from scpf.ir import BooleanIR, BoxIR, CylinderIR, PlacementIR, SphereIR, normalize_shape


class BooleanAuthoringIRTests(unittest.TestCase):
    def test_cut_preserves_target_tool_and_parameter_identity(self):
        thickness = Parameter("thickness", 12)
        bore = Parameter("bore", 10)
        x = Parameter("bore_x", 8)
        shape = Box(60, 40, thickness, anchor=Anchor.BOTTOM) - Cylinder(
            d=bore,
            h=thickness + 20,
        ).at(x, 0, 0)

        model = normalize_shape(shape)
        self.assertIsInstance(model.root, BooleanIR)
        self.assertEqual(model.root.operation, "cut")
        self.assertIsInstance(model.root.target, PlacementIR)
        self.assertIsInstance(model.root.target.primitive, BoxIR)
        self.assertIsInstance(model.root.tool, PlacementIR)
        self.assertIsInstance(model.root.tool.primitive, CylinderIR)
        self.assertEqual(model.root.tool.point, (x, 0, 0))
        self.assertEqual(
            [parameter.name for parameter in model.parameters],
            ["thickness", "bore", "bore_x"],
        )

    def test_recursive_boolean_order_is_semantic(self):
        shape = (Sphere(20) + Box(30, 30, 20)) - Cylinder(d=8, h=60)
        model = normalize_shape(shape)
        self.assertIsInstance(model.root, BooleanIR)
        self.assertEqual(model.root.operation, "cut")
        self.assertIsInstance(model.root.target, BooleanIR)
        self.assertEqual(model.root.target.operation, "join")
        self.assertIsInstance(model.root.target.target.primitive, SphereIR)


if __name__ == "__main__":
    unittest.main()
