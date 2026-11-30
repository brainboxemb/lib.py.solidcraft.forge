"""OO body-history authoring -> semantic IR contracts."""
import unittest

from scpf import Anchor, Box, Cylinder, Faces, Parameter, Rectangle2D, Sketch, Sphere
from scpf.ir import (
    BooleanIR,
    ExtrudeIR,
    PlacementIR,
    ShellIR,
    TranslationIR,
    normalize_shape,
)


class BodyAuthoringIRTests(unittest.TestCase):
    def test_translation_matrix_preserves_recursive_body_order(self):
        primitive = normalize_shape(Box(20, 10, 6).move(x=10, y=-4, z=3))
        self.assertIsInstance(primitive.root, PlacementIR)
        self.assertEqual(primitive.root.point, (10, -4, 3))

        cases = (
            ("join", Box(20, 20, 10) + Sphere(6)),
            ("cut", Box(20, 20, 10) - Cylinder(d=5, h=14)),
            ("intersect", Box(20, 20, 10) & Sphere(8)),
        )
        for operation, body in cases:
            with self.subTest(operation=operation):
                model = normalize_shape(body.move(x=7, y=-3, z=2))
                self.assertIsInstance(model.root, TranslationIR)
                self.assertEqual(model.root.offset, (7, -3, 2))
                self.assertIsInstance(model.root.body, BooleanIR)
                self.assertEqual(model.root.body.operation, operation)

        nested = normalize_shape(
            (Box(20, 20, 10) - Cylinder(d=5, h=14))
            .move(x=5, z=2)
            .move(x=7, y=3, z=-1)
        )
        self.assertIsInstance(nested.root, TranslationIR)
        self.assertEqual(nested.root.offset, (12, 3, 1))
        self.assertNotIsInstance(nested.root.body, TranslationIR)

    def test_shell_is_typed_body_history_with_semantic_open_face(self):
        wall = Parameter("wall", 2)
        model = normalize_shape(
            Box(80, 50, 30, anchor=Anchor.BOTTOM).shell(
                wall,
                open=Faces.TOP,
            )
        )
        self.assertIsInstance(model.root, ShellIR)
        self.assertIsInstance(model.root.base, PlacementIR)
        self.assertIs(model.root.thickness, wall)
        self.assertEqual(
            [parameter.name for parameter in model.parameters],
            ["wall"],
        )



    def test_nested_translation_combines_offsets_and_preserves_boolean_order(self):
        body = Box(20, 20, 10) - Cylinder(d=5, h=14)
        model = normalize_shape(
            body.move(x=5, z=2).move(x=7, y=3, z=-1)
        )
        self.assertIsInstance(model.root, TranslationIR)
        self.assertEqual(model.root.offset, (12, 3, 1))
        self.assertIsInstance(model.root.body, BooleanIR)
        self.assertNotIsInstance(model.root.body, TranslationIR)

    def test_translation_of_standalone_extrude_is_typed(self):
        with Sketch(name="MovedExtrude", plane="XY") as sketch:
            Rectangle2D(20, 10)
        model = normalize_shape(sketch.extrude(5).move(x=10))
        self.assertIsInstance(model.root, TranslationIR)
        self.assertEqual(model.root.offset, (10, 0, 0))
        self.assertIsInstance(model.root.body, ExtrudeIR)
        self.assertEqual(model.root.body.operation, "new_body")
        self.assertIsNone(model.root.body.sketch.support)

    def test_symbolic_move_offset_remains_a_parameter_dependency(self):
        shift = Parameter("shift", 12)
        with Sketch(name="ParamMovedExtrude", plane="XY") as sketch:
            Rectangle2D(20, 10)
        model = normalize_shape(
            sketch.extrude(5).move(x=shift).move(y=3)
        )
        self.assertIsInstance(model.root, TranslationIR)
        self.assertEqual(model.root.offset[0], shift)
        self.assertEqual(model.root.offset[1:], (3, 0))
        self.assertEqual(
            [parameter.name for parameter in model.parameters],
            ["shift"],
        )

if __name__ == "__main__":
    unittest.main()
