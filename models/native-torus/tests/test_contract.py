"""Command contract for the typed native Torus fixture."""

import unittest
from pathlib import Path

from scpf.runner import run_script


ROOT = Path(__file__).resolve().parents[3]
MODEL = ROOT / "models/native-torus/scpf/model.py"


class NativeTorusContractTests(unittest.TestCase):
    def setUp(self):
        self.commands = run_script(MODEL)["commands"]

    def test_emits_one_native_torus_feature(self):
        torus = [
            row for row in self.commands
            if row["command"] == "solid.torus"
        ]
        self.assertEqual(len(torus), 1)
        self.assertEqual(
            torus[0]["params"],
            {
                "major": "major_radius",
                "minor": "minor_radius",
                "center": [0, 0, 0],
                "operation": "new",
                "body_name": "NativeTorus",
            },
        )

    def test_torus_parameters_remain_lengths(self):
        units = {
            row["params"]["name"]: row["params"]["unit"]
            for row in self.commands
            if row["command"] == "parameters.add"
        }
        self.assertEqual(
            units,
            {"major_radius": "mm", "minor_radius": "mm"},
        )


if __name__ == "__main__":
    unittest.main()
