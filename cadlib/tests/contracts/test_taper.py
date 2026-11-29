"""Public taper contract after migration to typed semantic IR."""
import json
import unittest

from scpf import Anchor, Box, Parameter
from scpf.compiler import compile_model


class TaperContractTests(unittest.TestCase):
    def test_taper_keeps_native_extrude_and_loft_history(self):
        document = compile_model(
            Box(40, 30, 10, anchor=Anchor.BOTTOM).taper(
                from_z=2,
                inset=1,
            ),
            "Taper",
        )
        commands = [row["command"] for row in document["commands"]]
        self.assertEqual(commands.count("sketch.create"), 3)
        self.assertEqual(commands.count("sketch.rectangle.two_point"), 3)
        self.assertEqual(commands.count("sketch.finish"), 3)
        self.assertEqual(commands.count("solid.extrude"), 1)
        self.assertEqual(commands.count("solid.loft"), 1)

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
