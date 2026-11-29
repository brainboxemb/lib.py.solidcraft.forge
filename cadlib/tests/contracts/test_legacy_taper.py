"""Explicit compatibility contract for taper while no TaperIR exists.

TaperedBoxShape is a typed frontend object, but semantic normalization currently
falls back to LegacyShapeIR. Keep only the backend behavior that must survive
until taper receives its own semantic IR owner.
"""
import json
import unittest

from scpf import Anchor, Box, Parameter
from scpf.compiler import compile_model
from scpf.ir import LegacyShapeIR, normalize_shape


class LegacyTaperContractTests(unittest.TestCase):
    def test_taper_is_explicitly_visible_as_remaining_legacy_ir(self):
        model = normalize_shape(
            Box(40, 30, 10).taper(from_z=2, inset=1)
        )
        self.assertIsInstance(model.root, LegacyShapeIR)
        self.assertEqual(model.root.source_kind, "tapered_box")

    def test_taper_measures_from_bottom_for_center_and_bottom_anchors(self):
        for anchor, expected in (
            (Anchor.CENTER, [-5.0, -3.0, 5.0]),
            (Anchor.BOTTOM, [0, 2, 10]),
        ):
            with self.subTest(anchor=anchor):
                commands = compile_model(
                    Box(40, 30, 10, anchor=anchor).taper(
                        from_z=2,
                        inset=1,
                    ),
                    "Taper",
                )["commands"]
                sketches = [
                    row["params"]
                    for row in commands
                    if row["command"] == "sketch.create"
                ]
                self.assertEqual(
                    [row.get("offset", 0) for row in sketches],
                    expected,
                )

    def test_parameterized_taper_document_remains_serializable(self):
        length = Parameter("length", 159.70)
        width = Parameter("width", 319.71)
        depth = Parameter("depth", 14.50)
        start = Parameter("front_depth", 2.0)
        inset = Parameter("rear_inset", 1.25)

        for anchor in (Anchor.CENTER, Anchor.BOTTOM):
            with self.subTest(anchor=anchor):
                document = compile_model(
                    Box(length, width, depth, anchor=anchor).taper(
                        from_z=start,
                        inset=inset,
                    ),
                    "ParametricTaper",
                )
                json.dumps(document)
                rectangles = [
                    row["params"]
                    for row in document["commands"]
                    if row["command"] == "sketch.rectangle.two_point"
                ]
                self.assertEqual(len(rectangles), 3)
                for rectangle in rectangles:
                    for value in (*rectangle["p0"], *rectangle["p1"]):
                        self.assertNotIn("Expression(", str(value))
                        self.assertNotIn("value=", str(value))
                self.assertIn("rear_inset", str(rectangles[2]["p0"]))


if __name__ == "__main__":
    unittest.main()
