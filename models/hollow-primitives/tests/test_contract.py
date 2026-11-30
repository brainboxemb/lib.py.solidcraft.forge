"""Integration contract for Tube and RectTube native Shell lowering."""

from pathlib import Path
import unittest

from scpf.runner import run_script


ROOT = Path(__file__).resolve().parents[3]
MODEL = ROOT / "models/hollow-primitives/scpf/model.py"


class HollowPrimitiveCommandTests(unittest.TestCase):
    def test_both_constructors_use_existing_native_shell_pipeline(self):
        commands = run_script(MODEL)["commands"]

        self.assertEqual(
            sum(row["command"] == "solid.shell" for row in commands),
            2,
        )
        self.assertEqual(
            sum(row["command"] == "solid.cylinder" for row in commands),
            1,
        )
        self.assertEqual(
            sum(row["command"] == "solid.box" for row in commands),
            1,
        )
        self.assertFalse(
            any(row["command"] == "solid.pipe" for row in commands)
        )

        face_normals = [
            row["bind"][next(iter(row["bind"]))]["where"]["plane_normal"]
            for row in commands
            if row["command"] == "model.faces"
        ]
        self.assertEqual(
            face_normals,
            [
                [0, 0, -1],
                [0, 0, 1],
                [0, 0, -1],
                [0, 0, 1],
            ],
        )


if __name__ == "__main__":
    unittest.main()
