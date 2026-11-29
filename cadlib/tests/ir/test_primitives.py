"""OO primitive authoring -> semantic IR contracts."""
import unittest

from scpf import Anchor, Box, Cone, Cylinder, Parameter, Sphere
from scpf.ir import BoxIR, ConeIR, CylinderIR, PlacementIR, SphereIR, normalize_shape


class PrimitiveAuthoringIRTests(unittest.TestCase):
    def test_primitive_family_normalizes_without_backend(self):
        cases = (
            (Box(40, 30, 10, anchor=Anchor.BOTTOM), BoxIR),
            (Cylinder(d=12, h=20), CylinderIR),
            (Sphere(20), SphereIR),
            (Cone(d=18, top_d=10, h=8, anchor=Anchor.BOTTOM), ConeIR),
        )
        for shape, primitive_type in cases:
            with self.subTest(primitive=primitive_type.__name__):
                model = normalize_shape(shape)
                self.assertIsInstance(model.root, PlacementIR)
                self.assertIsInstance(model.root.primitive, primitive_type)

    def test_parameter_identity_survives_authoring_to_ir(self):
        length = Parameter("length", 40)
        width = Parameter("width", 30)
        height = Parameter("height", 10)
        model = normalize_shape(
            Box(length, width, height, anchor=Anchor.BOTTOM)
        )
        self.assertEqual(
            [parameter.name for parameter in model.parameters],
            ["length", "width", "height"],
        )
        self.assertIs(model.root.primitive.length, length)
        self.assertIs(model.root.primitive.width, width)
        self.assertIs(model.root.primitive.height, height)


    def test_typed_primitive_parameter_order_is_semantic_not_attribute_order(self):
        cylinder_height = Parameter("cylinder_height", 30)
        cylinder_diameter = Parameter("cylinder_diameter", 10)
        cylinder = normalize_shape(
            Cylinder(d=cylinder_diameter, h=cylinder_height)
        )
        self.assertEqual(
            [parameter.name for parameter in cylinder.parameters],
            ["cylinder_height", "cylinder_diameter"],
        )

        cone_height = Parameter("cone_height", 8)
        cone_diameter = Parameter("cone_diameter", 18)
        cone_top = Parameter("cone_top", 10)
        cone = normalize_shape(
            Cone(d=cone_diameter, top_d=cone_top, h=cone_height)
        )
        self.assertEqual(
            [parameter.name for parameter in cone.parameters],
            ["cone_height", "cone_diameter", "cone_top"],
        )


if __name__ == "__main__":
    unittest.main()
