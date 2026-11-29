"""OO Boolean authoring -> semantic IR contracts."""
import unittest

from scpf import Anchor, Axis, Box, Cone, Cylinder, Parameter, Sphere
from scpf.ir import (
    BooleanIR,
    BoxIR,
    ConeIR,
    CylinderIR,
    LegacyShapeIR,
    PlacementIR,
    SphereIR,
    normalize_shape,
)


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



    def test_primitive_csg_family_keeps_recursive_semantic_order(self):
        shape = Sphere(20)
        shape = shape + Box(30, 30, 20).move(x=18, z=10)
        shape = shape - Cylinder(d=8, h=60, axis=Axis.X)
        shape = shape & Box(50, 50, 30).move(z=15)

        root = normalize_shape(shape).root
        self.assertIsInstance(root, BooleanIR)
        self.assertEqual(root.operation, "intersect")
        self.assertIsInstance(root.tool, PlacementIR)
        self.assertIsInstance(root.tool.primitive, BoxIR)

        cut = root.target
        self.assertIsInstance(cut, BooleanIR)
        self.assertEqual(cut.operation, "cut")
        self.assertIsInstance(cut.tool.primitive, CylinderIR)

        join = cut.target
        self.assertIsInstance(join, BooleanIR)
        self.assertEqual(join.operation, "join")
        self.assertIsInstance(join.target.primitive, SphereIR)
        self.assertIsInstance(join.tool.primitive, BoxIR)

    def test_cone_boolean_placement_stays_typed(self):
        cone = Cone(
            d=10,
            top_d=0,
            h=20,
            anchor=Anchor.BOTTOM,
        ).at(0, 0, 5, anchor=Anchor.BOTTOM)
        root = normalize_shape(
            Box(30, 30, 30, anchor=Anchor.BOTTOM) - cone
        ).root
        self.assertIsInstance(root, BooleanIR)
        self.assertEqual(root.operation, "cut")
        self.assertIsInstance(root.tool, PlacementIR)
        self.assertIsInstance(root.tool.primitive, ConeIR)
        self.assertEqual(root.tool.point, (0, 0, 5))
        self.assertEqual(root.tool.anchor, (0, 0, -1))

    def test_boolean_node_rejects_non_body_and_assigned_material_operands(self):
        placed = normalize_shape(Box(10, 10, 10)).root
        legacy = LegacyShapeIR(
            shape=Box(2, 2, 2).with_appearance("#112233"),
            source_kind="appearance_assignment",
        )
        with self.assertRaisesRegex(ValueError, "tool must be typed BodyIR"):
            BooleanIR(operation="join", target=placed, tool=legacy)

        assigned = Box(10, 10, 10).with_appearance("#112233")
        with self.assertRaisesRegex(TypeError, "cannot be combined"):
            _ = assigned + Box(2, 2, 2)

if __name__ == "__main__":
    unittest.main()
