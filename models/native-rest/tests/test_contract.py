"""Command contract for the typed native Rest fixture."""

import unittest
from pathlib import Path

from scpf.runner import run_script


ROOT = Path(__file__).resolve().parents[3]
MODEL = ROOT / "models/native-rest/scpf/model.py"


class NativeRestContractTests(unittest.TestCase):
    def setUp(self):
        self.commands = run_script(MODEL)["commands"]

    def test_emits_one_native_rectangular_rest_feature(self):
        rest = [
            row for row in self.commands
            if row["command"] == "plastic.rest"
        ]
        self.assertEqual(len(rest), 1)
        self.assertEqual(
            rest[0]["params"],
            {
                "position": [0, 0, 3],
                "width": "rest_width",
                "height": "rest_height",
                "body": "NativeRest",
                "length": "rest_length",
                "along": [1, 0, 0],
            },
        )

    def test_rest_dimensions_remain_lengths(self):
        units = {
            row["params"]["name"]: row["params"]["unit"]
            for row in self.commands
            if row["command"] == "parameters.add"
        }
        self.assertEqual(
            units,
            {
                "rest_width": "mm",
                "rest_length": "mm",
                "rest_height": "mm",
            },
        )


if __name__ == "__main__":
    unittest.main()
