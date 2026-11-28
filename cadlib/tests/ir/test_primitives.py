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


if __name__ == "__main__":
    unittest.main()
