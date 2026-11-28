"""OO body-history authoring -> semantic IR contracts."""
import unittest

from scpf import Anchor, Box, Faces, Parameter
from scpf.ir import PlacementIR, ShellIR, normalize_shape


class BodyAuthoringIRTests(unittest.TestCase):
    def test_shell_is_typed_body_history_with_semantic_open_face(self):
        wall = Parameter("wall", 2)
        model = normalize_shape(
            Box(80, 50, 30, anchor=Anchor.BOTTOM).shell(
                wall,
                open=Faces.TOP,
            )
        )
        self.assertIsInstance(model.root, ShellIR)
        self.assertIsInstance(model.root.base, PlacementIR)
        self.assertIs(model.root.thickness, wall)
        self.assertEqual(
            [parameter.name for parameter in model.parameters],
            ["wall"],
        )


if __name__ == "__main__":
    unittest.main()
