"""Presentation authoring -> semantic body-history IR."""
import unittest

from scpf import Box
from scpf.ir import (
    AppearanceAssignmentIR,
    MaterialAssignmentIR,
    PlacementIR,
    normalize_shape,
)


class PresentationAuthoringIRTests(unittest.TestCase):
    def test_appearance_wraps_typed_body_history(self):
        root = normalize_shape(
            Box(40, 30, 10).with_appearance("#ffd21a")
        ).root
        self.assertIsInstance(root, AppearanceAssignmentIR)
        self.assertIsInstance(root.base, PlacementIR)
        self.assertEqual(root.color, "#FFD21A")

    def test_material_wraps_typed_body_history(self):
        root = normalize_shape(
            Box(40, 30, 10).with_material(
                "test board",
                density_g_cm3=0.55,
            )
        ).root
        self.assertIsInstance(root, MaterialAssignmentIR)
        self.assertIsInstance(root.base, PlacementIR)
        self.assertEqual(root.name, "test board")
        self.assertEqual(root.density_g_cm3, 0.55)


if __name__ == "__main__":
    unittest.main()
