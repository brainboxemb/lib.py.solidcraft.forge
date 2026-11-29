"""Primitive lowering contracts for the Mitcad backend."""

from pathlib import Path
import unittest

from scpf import Anchor, Box, Cylinder
from scpf.backends.mitcad import compile_model
from scpf.compiler import ModelError
from scpf.runner import run_script

ROOT = Path(__file__).resolve().parents[6]
SIMPLE_BOX = ROOT / "models/simple-box/scpf/model.py"


class MitcadPrimitiveTests(unittest.TestCase):
    def test_simple_box_source_is_unchanged_across_backends(self):
        solidcraft = run_script(SIMPLE_BOX)
        mitcad = run_script(SIMPLE_BOX, backend="mitcad")

        self.assertEqual(
            [row["command"] for row in solidcraft["commands"] if row["command"] != "parameters.add"],
            ["solid.box"],
        )
        self.assertEqual(mitcad["format"], "scpf-mitcad")
        self.assertEqual(mitcad["backend"], "mitcad")
        self.assertEqual(
            [row["cmd"] for row in mitcad["commands"]],
            ["add_parameter", "add_parameter", "add_parameter", "add_feature"],
        )

        feature = mitcad["commands"][-1]
        self.assertEqual(feature["name"], "SimpleBox")
        self.assertEqual(
            feature["def"],
            {
                "type": "box",
                "plane": "xy",
                "corner": ["-(length / 2)", "-(width / 2)"],
                "length": "length",
                "width": "width",
                "height": "height",
                "symmetric": False,
                "operation": "new_body",
                "participants": [],
            },
        )

    def test_centered_box_uses_native_mitcad_symmetric_height(self):
        document = compile_model(
            Box(40, 30, 10, anchor=Anchor.CENTER),
            "CenteredBox",
        )
        feature = document["commands"][-1]["def"]
        self.assertEqual(feature["corner"], [-20.0, -15.0])
        self.assertTrue(feature["symmetric"])

    def test_axial_primitive_offset_fails_closed_until_qualified(self):
        with self.assertRaisesRegex(
            ModelError,
            "axial coordinate on the origin plane",
        ):
            compile_model(
                Cylinder(d=10, h=20).at(8, -5, 3),
                "AxiallyOffsetCylinder",
            )


if __name__ == "__main__":
    unittest.main()
