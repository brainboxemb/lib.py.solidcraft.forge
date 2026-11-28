"""Boolean and topology-operation lowering contracts for the Mitcad backend."""

from pathlib import Path
import unittest

from scpf import Anchor, Box, Cone
from scpf.backends.mitcad import compile_model
from scpf.runner import run_script

ROOT = Path(__file__).resolve().parents[4]
TOPOLOGY_BOX = ROOT / "models/topology-face-boundary-box/scpf/model.py"
CYLINDER_SUBTRACT = ROOT / "models/cylinder-subtract/scpf/model.py"


class MitcadOperationTests(unittest.TestCase):
    def test_face_boundary_chamfer_uses_native_filter_and_runtime_body_binding(self):
        document = run_script(TOPOLOGY_BOX, backend="mitcad")
        self.assertEqual([row["cmd"] for row in document["commands"]], ["add_feature"])
        self.assertEqual(len(document["replay"]), 1)
        stage = document["replay"][0]
        self.assertEqual(stage["bind_single_body"], "body")
        definition = stage["commands"][0]["def"]
        self.assertEqual(definition["type"], "chamfer")
        self.assertEqual(definition["body"], {"$mitcad_bind": "body"})
        self.assertEqual(
            stage["bind_face_boundary_edges"],
            {
                "name": "edges",
                "body": "body",
                "face": {
                    "surface": "plane",
                    "normal": [0, 0, 1],
                    "normal_tolerance": 1e-06,
                },
            },
        )
        self.assertEqual(
            definition["edges"],
            {"$mitcad_bind": "edges"},
        )
        self.assertEqual(
            definition["size"],
            {"type": "equal_distance", "distance": 2},
        )

    def test_cylinder_subtract_uses_native_cylinder_cut_without_body_ids(self):
        solidcraft = run_script(CYLINDER_SUBTRACT)
        document = run_script(CYLINDER_SUBTRACT, backend="mitcad")

        self.assertEqual(
            [
                row["command"]
                for row in solidcraft["commands"]
                if row["command"].startswith("solid.")
            ],
            ["solid.box", "solid.cylinder"],
        )
        features = [
            row["def"]
            for row in document["commands"]
            if row["cmd"] == "add_feature"
        ]
        self.assertEqual(
            [feature["type"] for feature in features],
            ["box", "cylinder"],
        )
        self.assertEqual(features[0]["operation"], "new_body")
        self.assertEqual(features[1]["operation"], "cut")
        self.assertEqual(features[1]["participants"], [])
        self.assertEqual(features[1]["center"], ["bore_x", "bore_y"])
        self.assertFalse(any(
            isinstance(value, str) and value.startswith("F")
            for feature in features
            for value in feature.values()
        ))

    def test_cone_boolean_uses_native_csg_operation(self):
        document = compile_model(
            Cone(
                d=10,
                h=20,
                anchor=Anchor.BOTTOM,
            )
            + Box(10, 10, 10, anchor=Anchor.BOTTOM),
            "ConeBooleanTest",
        )
        features = [
            row["def"]
            for row in document["commands"]
            if row["cmd"] == "add_feature"
        ]
        self.assertEqual(
            [feature["type"] for feature in features],
            ["cone", "box"],
        )
        self.assertEqual(features[0]["operation"], "new_body")
        self.assertEqual(features[1]["operation"], "join")


if __name__ == "__main__":
    unittest.main()
