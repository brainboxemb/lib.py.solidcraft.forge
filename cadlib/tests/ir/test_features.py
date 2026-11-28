"""OO feature authoring -> semantic IR contracts."""
import unittest

from scpf import Anchor, Box, Depth, Hole, Parameter
from scpf.ir import FeaturePlacementIR, HoleIR, PlacementIR, normalize_shape


class FeatureAuthoringIRTests(unittest.TestCase):
    def test_anchored_hole_is_typed_feature_history(self):
        x = Parameter("hole_x", 7)
        diameter = Parameter("bore_d", 6)
        plate = Box(60, 40, 10, anchor=Anchor.BOTTOM)
        hole = Hole(d=diameter, depth=Depth.THROUGH_ALL).attach(
            plate,
            parent=Anchor.TOP,
            child=Anchor.BOTTOM,
            offset=(x, 0),
        )

        model = normalize_shape(plate + hole)
        self.assertIsInstance(model.root, HoleIR)
        self.assertIsInstance(model.root.target, PlacementIR)
        self.assertIsInstance(model.root.placement, FeaturePlacementIR)
        self.assertEqual(model.root.placement.mode, "anchored")
        self.assertEqual(model.root.placement.parent_anchor, "top")
        self.assertEqual(model.root.placement.child_anchor, "bottom")
        self.assertEqual(model.root.placement.offset, (x, 0))
        self.assertEqual(
            {parameter.name for parameter in model.parameters},
            {"hole_x", "bore_d"},
        )


if __name__ == "__main__":
    unittest.main()
