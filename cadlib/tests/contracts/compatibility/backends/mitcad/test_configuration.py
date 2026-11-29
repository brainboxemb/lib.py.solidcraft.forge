"""Configuration lowering and semantic feature-identity contracts for Mitcad."""
from copy import copy

from pathlib import Path
import unittest

from scpf import Axis, Box, Cylinder, Sphere
from scpf.backends.mitcad import compile_ir
from scpf.compiler import ModelError
from scpf.ir import normalize_model
from scpf.runner import run_script

ROOT = Path(__file__).resolve().parents[6]
CONFIGURATION_TABLE = ROOT / "models/configuration-table/scpf/model.py"
SHIFTED_AXIS_REVOLVE = ROOT / "models/shifted-axis-revolve/scpf/model.py"


class MitcadConfigurationTests(unittest.TestCase):
    def test_shifted_axis_configuration_lowers_semantic_feature_identity(self):
        document = run_script(SHIFTED_AXIS_REVOLVE, backend="mitcad")

        self.assertEqual(document["format"], "scpf-mitcad")
        self.assertEqual(len(document["replay"]), 1)
        stage = document["replay"][0]
        self.assertEqual(stage["bind_single_body"], "body")

        commands = stage["commands"]
        revolve = next(
            row
            for row in commands
            if row.get("cmd") == "add_feature"
            and row.get("def", {}).get("type") == "revolve"
        )
        self.assertEqual(revolve["as"], "configured_feature")
        self.assertEqual(revolve["def"]["operation"], "cut")

        sketch = next(
            row
            for row in commands
            if row.get("cmd") == "add_feature"
            and row.get("def", {}).get("type") == "sketch"
        )["def"]
        dimension_values = [
            str(row.get("value"))
            for row in sketch["dimensions"]
        ]
        self.assertTrue(any("axis_x" in value for value in dimension_values))
        self.assertTrue(any("relief_d" in value for value in dimension_values))
        self.assertTrue(any("core_d" in value for value in dimension_values))

        private = next(
            row["name"]
            for row in commands
            if row.get("cmd") == "add_parameter"
            and row.get("name", "").startswith("__forge_suppress_root")
        )
        self.assertNotIn(
            private,
            [row.get("name") for row in document["commands"]],
        )

        table = next(
            row["configurations"]
            for row in commands
            if row.get("cmd") == "set_configurations"
        )
        self.assertEqual(table["default"], "Cut")
        self.assertEqual(
            [row["name"] for row in table["rows"]],
            ["Cut", "Suppressed"],
        )
        self.assertEqual(table["parameters"], [private])

        suppression = next(
            row for row in commands
            if row.get("cmd") == "suppress_feature"
        )
        self.assertEqual(
            suppression["uid"],
            {"ref": "configured_feature.uid"},
        )
        self.assertEqual(
            suppression["expression"],
            f"{private} > 0",
        )
        self.assertEqual(
            commands[-1],
            {"cmd": "apply_configuration", "name": "Cut"},
        )

    def test_nested_boolean_configuration_binds_semantic_feature_result(self):
        sphere = Sphere(20)
        extension = Box(30, 30, 20).move(x=18, z=10)
        joined = sphere + extension
        bore = Cylinder(d=8, h=60, axis=Axis.X)
        cut = joined - bore
        clip = Box(50, 50, 30).move(z=15)
        design = cut & clip

        configured = design.configure(
            active="Clipped",
            columns=(clip,),
            rows={"Clipped": (False,), "Unclipped": (True,)},
        )
        document = compile_ir(
            normalize_model(configured),
            "PrimitiveCsgConfigured",
        )
        features = [
            row for row in document["commands"]
            if row.get("cmd") == "add_feature"
        ]
        self.assertEqual(
            [row["def"]["operation"] for row in features],
            ["new_body", "join", "cut", "intersect"],
        )
        bound = [row for row in features if row.get("as") == "configured_feature"]
        self.assertEqual(len(bound), 1)
        self.assertEqual(bound[0]["def"]["operation"], "intersect")

        suppression = next(
            row for row in document["commands"]
            if row.get("cmd") == "suppress_feature"
        )
        self.assertEqual(
            suppression["uid"],
            {"ref": "configured_feature.uid"},
        )
        self.assertEqual(document["commands"][-1], {
            "cmd": "apply_configuration",
            "name": "Clipped",
        })

        bore_design = copy(design)
        object.__setattr__(bore_design, "_configuration", None)
        bore_configured = bore_design.configure(
            active="Bored",
            columns=(bore,),
            rows={"Bored": (False,), "Solid": (True,)},
        )
        bore_document = compile_ir(
            normalize_model(bore_configured),
            "PrimitiveCsgBoreConfigured",
        )
        bore_features = [
            row for row in bore_document["commands"]
            if row.get("cmd") == "add_feature"
        ]
        bore_bound = [
            row for row in bore_features
            if row.get("as") == "configured_feature"
        ]
        self.assertEqual(len(bore_bound), 1)
        self.assertEqual(bore_bound[0]["def"]["type"], "cylinder")
        self.assertEqual(bore_bound[0]["def"]["operation"], "cut")

    def test_configuration_table_fails_closed_on_mitcad(self):
        with self.assertRaisesRegex(
            ModelError,
            "does not support Forge configurations",
        ):
            run_script(CONFIGURATION_TABLE, backend="mitcad")


if __name__ == "__main__":
    unittest.main()
