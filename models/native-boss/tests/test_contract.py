"""Command contract for the typed native Boss fixture."""

import unittest
from pathlib import Path

from scpf.runner import run_script


ROOT = Path(__file__).resolve().parents[3]
MODEL = ROOT / "models/native-boss/scpf/model.py"


class NativeBossContractTests(unittest.TestCase):
    def setUp(self):
        self.commands = run_script(MODEL)["commands"]

    def test_emits_one_native_boss_feature(self):
        boss = [
            row for row in self.commands
            if row["command"] == "plastic.boss"
        ]
        self.assertEqual(len(boss), 1)
        self.assertEqual(
            boss[0]["params"],
            {
                "position": [0, 0, 8],
                "diameter": "boss_diameter",
                "height": "boss_height",
                "body": "NativeBoss",
                "hole_diameter": "boss_hole_diameter",
                "direction": [0, 0, 1],
            },
        )

    def test_boss_parameters_remain_lengths(self):
        units = {
            row["params"]["name"]: row["params"]["unit"]
            for row in self.commands
            if row["command"] == "parameters.add"
        }
        self.assertEqual(
            units,
            {
                "boss_diameter": "mm",
                "boss_height": "mm",
                "boss_hole_diameter": "mm",
            },
        )


if __name__ == "__main__":
    unittest.main()
