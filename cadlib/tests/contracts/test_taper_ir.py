"""Semantic IR and SolidCraft backend contract for Shape.taper()."""
import json
import unittest

from scpf import Anchor, Box, Depth, Hole, Parameter
from scpf.compiler import compile_model
from scpf.ir import HoleIR, TaperIR, dumps_model_ir, loads_model_ir, normalize_shape


class TaperIRContractTests(unittest.TestCase):
    def test_taper_has_typed_semantic_ir_and_round_trips(self):
        model = normalize_shape(Box(40, 30, 10).taper(from_z=2, inset=1))
        self.assertIsInstance(model.root, TaperIR)
        self.assertEqual(loads_model_ir(dumps_model_ir(model)), model)

    def test_taper_measures_from_bottom_for_center_and_bottom_anchors(self):
        for anchor, expected_offsets in (
            (Anchor.CENTER, [-5.0, -3.0]),
            (Anchor.BOTTOM, [0, 2]),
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
                    expected_offsets,
                )
                extrudes = [
                    row["params"]
                    for row in commands
                    if row["command"] == "solid.extrude"
                ]
                self.assertEqual(len(extrudes), 2)
                self.assertNotIn("taper", extrudes[0])
                self.assertEqual(extrudes[1]["operation"], "join")
                self.assertEqual(extrudes[1]["targets"], ["Taper"])
                self.assertTrue(str(extrudes[1]["taper"]).startswith("-"))
                self.assertTrue(str(extrudes[1]["taper"]).endswith(" deg"))
                self.assertFalse(any(
                    row["command"] == "solid.loft"
                    for row in commands
                ))

    def test_taper_remains_a_valid_anchored_feature_target(self):
        taper = Box(40, 30, 10, anchor=Anchor.BOTTOM).taper(
            from_z=2,
            inset=1,
        )
        hole = Hole(d=5, depth=Depth.THROUGH_ALL).attach(
            taper,
            parent=Anchor.TOP,
            child=Anchor.BOTTOM,
        )
        model = normalize_shape(taper + hole)
        self.assertIsInstance(model.root, HoleIR)
        self.assertIsInstance(model.root.target, TaperIR)

        document = compile_model(taper + hole, "TaperWithHole")
        commands = [row["command"] for row in document["commands"]]
        native_holes = [
            row["params"]
            for row in document["commands"]
            if row["command"] == "solid.hole"
        ]
        self.assertEqual(
            native_holes,
            [{
                "position": [0, 0, 10],
                "diameter": 5,
                "targets": ["TaperWithHole"],
            }],
        )
        self.assertEqual(commands.count("solid.extrude"), 2)
        self.assertNotIn("sketch.circle.center", commands)
        self.assertNotIn("solid.loft", commands)

    def test_parameterized_taper_preserves_native_dependencies(self):
        length = Parameter("length", 159.70)
        width = Parameter("width", 319.71)
        depth = Parameter("depth", 14.50)
        start = Parameter("front_depth", 2.0)
        inset = Parameter("rear_inset", 1.25)

        for anchor in (Anchor.CENTER, Anchor.BOTTOM):
            with self.subTest(anchor=anchor):
                model = normalize_shape(
                    Box(length, width, depth, anchor=anchor).taper(
                        from_z=start,
                        inset=inset,
                    )
                )
                rendered_ir = dumps_model_ir(model)
                self.assertEqual(loads_model_ir(rendered_ir), model)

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
                self.assertEqual(len(rectangles), 2)
                for rectangle in rectangles:
                    for value in (*rectangle["p0"], *rectangle["p1"]):
                        self.assertNotIn("Expression(", str(value))
                        self.assertNotIn("value=", str(value))

                extrudes = [
                    row["params"]
                    for row in document["commands"]
                    if row["command"] == "solid.extrude"
                ]
                self.assertEqual(len(extrudes), 2)
                taper = str(extrudes[1]["taper"])
                self.assertIn("atan(", taper)
                self.assertIn("rear_inset", taper)
                self.assertIn("depth", taper)
                self.assertIn("front_depth", taper)
                self.assertNotIn("Expression(", taper)
                self.assertNotIn("value=", taper)
                self.assertFalse(any(
                    row["command"] == "solid.loft"
                    for row in document["commands"]
                ))


if __name__ == "__main__":
    unittest.main()
