"""Sketch, profile and revolve lowering contracts for the Mitcad backend."""

from pathlib import Path
import unittest

from scpf.runner import run_script

ROOT = Path(__file__).resolve().parents[4]
NEGATIVE_CIRCLE = ROOT / "models/circle-negative-extrude/scpf/model.py"
NATIVE_REVOLVE = ROOT / "models/native-revolve/scpf/model.py"


class MitcadSketchTests(unittest.TestCase):
    def test_negative_circle_extrude_is_native_sketch_plus_extrude(self):
        document = run_script(NEGATIVE_CIRCLE, backend="mitcad")
        self.assertEqual(
            [row["cmd"] for row in document["commands"]],
            [
                "add_parameter",
                "add_parameter",
                "add_feature",
                "add_feature",
            ],
        )
        sketch = document["commands"][-2]
        self.assertEqual(sketch["name"], "Profile")
        self.assertEqual(sketch["def"]["type"], "sketch")
        self.assertEqual(sketch["def"]["plane"], "xy")
        self.assertEqual(sketch["def"]["entities"][1]["type"], "circle")
        self.assertEqual(sketch["def"]["entities"][1]["radius"], 10.0)
        self.assertEqual(
            sketch["def"]["dimensions"],
            [
                {
                    "id": "k1",
                    "type": "diameter",
                    "curve": "c2",
                    "value": "diameter",
                }
            ],
        )

        extrusion = document["commands"][-1]
        self.assertEqual(extrusion["name"], "NegativeCircleExtrude")
        self.assertEqual(extrusion["def"]["type"], "extrude")
        self.assertEqual(
            extrusion["def"]["profiles"],
            [{"sketch": {"ref": "sk.uid"}, "point": [0, 0]}],
        )
        distance = str(extrusion["def"]["extent"]["distance"])
        self.assertTrue(distance.startswith("-("))
        self.assertIn("height", distance)
        self.assertEqual(extrusion["def"]["operation"], "new_body")

    def test_native_revolve_source_lowers_to_native_mitcad_revolve(self):
        document = run_script(NATIVE_REVOLVE, backend="mitcad")
        self.assertEqual(
            [row["cmd"] for row in document["commands"]],
            [
                "add_parameter",
                "add_parameter",
                "add_parameter",
                "add_feature",
                "add_feature",
            ],
        )
        self.assertEqual(
            [(row["name"], row["unit"]) for row in document["commands"][:3]],
            [
                ("radius", "mm"),
                ("length", "mm"),
                ("sweep", "deg"),
            ],
        )
        self.assertNotIn("value", document["commands"][2])
        self.assertEqual(
            document["commands"][2]["expression"],
            "360 deg",
        )
        sketch = document["commands"][-2]["def"]
        revolve = document["commands"][-1]["def"]
        self.assertEqual(sketch["type"], "sketch")
        self.assertEqual(
            [row["type"] for row in sketch["entities"]],
            [
                "point", "point", "point", "point",
                "line", "line", "line", "line",
            ],
        )
        self.assertEqual(
            [row["type"] for row in sketch["constraints"]],
            ["vertical", "horizontal", "vertical", "horizontal"],
        )
        self.assertEqual(
            [row["value"] for row in sketch["dimensions"]],
            ["radius", "length"],
        )
        self.assertEqual(
            [(row["type"], row["line"]) for row in sketch["dimensions"]],
            [("length", "c5"), ("length", "c6")],
        )
        self.assertEqual(revolve["type"], "revolve")
        self.assertEqual(revolve["axis"], "x")
        self.assertEqual(
            revolve["extent"],
            {"type": "angle", "angle": "sweep"},
        )
        self.assertEqual(revolve["operation"], "new_body")


if __name__ == "__main__":
    unittest.main()
