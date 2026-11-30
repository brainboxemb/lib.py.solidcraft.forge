"""OO primitive authoring -> semantic IR contracts."""
import unittest

from scpf import Anchor, Axis, Box, Cone, Cylinder, Parameter, Sphere, Torus
from scpf.ir import (
    BoxIR,
    ConeIR,
    CylinderIR,
    PlacementIR,
    PlaneIR,
    SphereIR,
    TorusIR,
    normalize_shape,
)


class PrimitiveAuthoringIRTests(unittest.TestCase):
    def test_primitive_family_normalizes_without_backend(self):
        cases = (
            (Box(40, 30, 10, anchor=Anchor.BOTTOM), BoxIR),
            (Cylinder(d=12, h=20), CylinderIR),
            (Sphere(20), SphereIR),
            (Torus(major=20, minor=5), TorusIR),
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

        torus_major = Parameter("torus_major", 20)
        torus_minor = Parameter("torus_minor", 5)
        torus = normalize_shape(
            Torus(major=torus_major, minor=torus_minor)
        )
        self.assertEqual(
            [parameter.name for parameter in torus.parameters],
            ["torus_major", "torus_minor"],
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



    def test_explicit_placement_and_anchor_state_is_backend_neutral(self):
        cases = (
            (
                Box(40, 30, 10, anchor=Anchor.BOTTOM).at(
                    4, 5, 6, anchor=Anchor.BOTTOM
                ),
                (4, 5, 6),
                (0, 0, -1),
                BoxIR,
            ),
            (
                Cylinder(d=12, h=20).at(8, -5, 3),
                (8, -5, 3),
                (0, 0, 0),
                CylinderIR,
            ),
            (
                Sphere(10).at(3, 4, 25, anchor=Anchor.TOP),
                (3, 4, 25),
                (0, 0, 1),
                SphereIR,
            ),
            (
                Torus(major=20, minor=5).at(
                    3, 4, 25, anchor=Anchor.TOP
                ),
                (3, 4, 25),
                (0, 0, 1),
                TorusIR,
            ),
            (
                Cone(
                    d=18,
                    top_d=10,
                    h=8,
                    anchor=Anchor.BOTTOM,
                ).at(0, 0, 18, anchor=Anchor.BOTTOM),
                (0, 0, 18),
                (0, 0, -1),
                ConeIR,
            ),
        )
        for authored, point, anchor, primitive_type in cases:
            with self.subTest(primitive=primitive_type.__name__):
                root = normalize_shape(authored).root
                self.assertIsInstance(root, PlacementIR)
                self.assertIsInstance(root.primitive, primitive_type)
                self.assertEqual(root.point, point)
                self.assertEqual(root.anchor, anchor)
                self.assertTrue(root.explicit)

    def test_symbolic_sphere_and_center_alignment_keep_dependencies(self):
        radius = Parameter("sphere_radius", 10)
        sphere_z = Parameter("sphere_z", 25)
        sphere = normalize_shape(
            Sphere(radius).at(
                3,
                4,
                sphere_z,
                anchor=Anchor.TOP,
            )
        )
        self.assertIs(sphere.root.primitive.radius, radius)
        self.assertIs(sphere.root.point[2], sphere_z)
        self.assertEqual(
            [parameter.name for parameter in sphere.parameters],
            ["sphere_radius", "sphere_z"],
        )

        target_width = Parameter("target_width", 40)
        target = Box(
            target_width,
            20,
            10,
            anchor=Anchor.LEFT,
        )
        aligned = normalize_shape(Box(10, 10, 10).at(target))
        self.assertEqual(
            [parameter.name for parameter in aligned.parameters],
            ["target_width"],
        )
        self.assertEqual(
            aligned.root.point[0].scalar_ir.operation,
            "divide",
        )

    def test_cone_axis_anchor_and_parameterized_frustum_are_semantic(self):
        height = Parameter("cone_height", 8)
        diameter = Parameter("cone_diameter", 18)
        top = Parameter("cone_top_diameter", 10)
        model = normalize_shape(
            Cone(
                d=diameter,
                top_d=top,
                h=height,
                anchor=Anchor.BOTTOM,
            )
        )
        self.assertIsInstance(model.root.primitive, ConeIR)
        self.assertEqual(model.root.anchor, (0, 0, -1))
        self.assertEqual(
            [parameter.name for parameter in model.parameters],
            ["cone_height", "cone_diameter", "cone_top_diameter"],
        )

        x_axis = normalize_shape(
            Cone(
                d=12,
                top_d=4,
                h=20,
                axis=Axis.X,
                anchor=Anchor.LEFT,
            )
        ).root
        self.assertEqual(x_axis.primitive.axis, "X")
        self.assertEqual(x_axis.anchor, (-1, 0, 0))

    def test_plane_ir_rejects_non_principal_or_invalid_origins(self):
        for kwargs in (
            {"orientation": "ZX"},
            {"orientation": "XY", "origin": (0, 0)},
            {"orientation": "XY", "origin": (0, 0, True)},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    PlaneIR(**kwargs)

if __name__ == "__main__":
    unittest.main()
