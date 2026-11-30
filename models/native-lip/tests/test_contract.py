"""Command contract for the typed native Lip fixture."""

import unittest
from pathlib import Path

from scpf.runner import run_script


ROOT = Path(__file__).resolve().parents[3]
MODEL = ROOT / "models/native-lip/scpf/model.py"


class NativeLipContractTests(unittest.TestCase):
    def setUp(self):
        self.commands = run_script(MODEL)["commands"]

    def test_emits_shell_then_one_native_lip_feature(self):
        shell = [
            row for row in self.commands
            if row["command"] == "solid.shell"
        ]
        lip = [
            row for row in self.commands
            if row["command"] == "plastic.lip"
        ]
        self.assertEqual(len(shell), 1)
        self.assertEqual(len(lip), 1)
        self.assertEqual(
            lip[0]["params"],
            {
                "face": [0, -18.5, 20],
                "width": "lip_width",
                "height": "lip_height",
                "body": "NativeLip",
            },
        )

    def test_lip_parameters_remain_lengths(self):
        units = {
            row["params"]["name"]: row["params"]["unit"]
            for row in self.commands
            if row["command"] == "parameters.add"
        }
        self.assertEqual(
            units,
            {
                "lip_width": "mm",
                "lip_height": "mm",
            },
        )


if __name__ == "__main__":
    unittest.main()
