"""Command contract for the typed native SnapFit fixture."""

import unittest
from pathlib import Path

from scpf.runner import run_script


ROOT = Path(__file__).resolve().parents[3]
MODEL = ROOT / "models/native-snap-fit/scpf/model.py"


class NativeSnapFitContractTests(unittest.TestCase):
    def setUp(self):
        self.commands = run_script(MODEL)["commands"]

    def test_emits_one_native_snap_fit_feature(self):
        snap_fit = [
            row for row in self.commands
            if row["command"] == "plastic.snap_fit"
        ]
        self.assertEqual(len(snap_fit), 1)
        self.assertEqual(
            snap_fit[0]["params"],
            {
                "position": [0, 0, 4],
                "hook": [1, 0, 0],
                "length": "snap_length",
                "thickness": "snap_thickness",
                "width": "snap_width",
                "catch_depth": "catch_depth",
                "catch_length": "catch_length",
                "body": "NativeSnapFit",
            },
        )

    def test_snap_fit_dimensions_remain_lengths(self):
        units = {
            row["params"]["name"]: row["params"]["unit"]
            for row in self.commands
            if row["command"] == "parameters.add"
        }
        self.assertEqual(
            units,
            {
                "snap_length": "mm",
                "snap_thickness": "mm",
                "snap_width": "mm",
                "catch_depth": "mm",
                "catch_length": "mm",
            },
        )


if __name__ == "__main__":
    unittest.main()
