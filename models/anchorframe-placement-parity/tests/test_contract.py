"""Command-contract parity for HUB75-like AnchorFrame qualification."""

from pathlib import Path
import unittest

from scpf.runner import run_script


ROOT = Path(__file__).resolve().parents[3]
ANCHORFRAME = ROOT / "models/anchorframe-placement-parity/scpf/anchorframe.py"
PLACEMENT = ROOT / "models/anchorframe-placement-parity/scpf/placement.py"


class AnchorFramePlacementParityTests(unittest.TestCase):
    def documents(self):
        return run_script(ANCHORFRAME), run_script(PLACEMENT)

    def test_variants_publish_the_same_root_parameters_and_group_policy(self):
        anchorframe, placement = self.documents()

        def parameters(document):
            return [
                (row["params"]["name"], row["params"]["expression"])
                for row in document["commands"]
                if row["command"] == "parameters.add"
            ]

        anchor_parameters = dict(parameters(anchorframe))
        self.assertEqual(
            anchor_parameters,
            {
                "opening_width": "120 mm",
                "board_depth": "80",
                "board_height": "60",
            },
        )
        self.assertEqual(
            dict(parameters(placement)),
            anchor_parameters,
        )

        for document in (anchorframe, placement):
            group = next(
                row["params"]
                for row in document["commands"]
                if row["command"] == "component.create"
                and row["params"]["name"] == "CornerBrackets"
            )
            self.assertFalse(group["grounded"])

    def test_anchorframe_variant_authors_eight_fully_clocked_rigid_joints(self):
        anchorframe, placement = self.documents()
        joints = [
            row["params"]
            for row in anchorframe["commands"]
            if row["command"] == "joint.create"
        ]
        self.assertEqual(len(joints), 8)
        self.assertFalse(
            any(row["command"] == "joint.origin" for row in anchorframe["commands"])
        )
        self.assertFalse(
            any(row["command"] == "joint.create" for row in placement["commands"])
        )

        expected_x = {
            (0.0, 0.0, -1.0),
            (1.0, 0.0, 0.0),
            (-1.0, 0.0, 0.0),
            (0.0, 0.0, 1.0),
        }
        for joint in joints:
            with self.subTest(name=joint["name"]):
                self.assertEqual(joint["type"], "rigid")
                self.assertIn("corner", joint["a"])
                self.assertIn("z", joint["a"])
                self.assertIn("x", joint["a"])
                self.assertIn(
                    tuple(joint["a"]["z"]),
                    {(0.0, -1.0, 0.0), (0.0, 1.0, 0.0)},
                )
                self.assertIn(tuple(joint["a"]["x"]), expected_x)
                self.assertEqual(joint["b"]["z"], [0.0, 0.0, 1.0])
                self.assertEqual(joint["b"]["x"], [1.0, 0.0, 0.0])


if __name__ == "__main__":
    unittest.main()
