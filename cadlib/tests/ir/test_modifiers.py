"""OO modifier authoring -> semantic IR contracts."""
import unittest

from scpf import Anchor, Box, Edges, Parameter
from scpf.ir import ChamferIR, FilletIR, ParallelEdgeSetIR, PlacementIR, normalize_shape


class ModifierAuthoringIRTests(unittest.TestCase):
    def test_vertical_fillet_keeps_selector_and_parameter_semantics(self):
        radius = Parameter("radius", 2)
        model = normalize_shape(
            Box(50, 40, 20, anchor=Anchor.BOTTOM).fillet(
                radius,
                edges=Edges.VERTICAL,
            )
        )
        self.assertIsInstance(model.root, FilletIR)
        self.assertIsInstance(model.root.base, PlacementIR)
        self.assertIs(model.root.radius, radius)
        self.assertEqual(model.root.edges, ParallelEdgeSetIR("Z"))

    def test_vertical_chamfer_keeps_same_semantic_edge_selector(self):
        model = normalize_shape(
            Box(50, 40, 20, anchor=Anchor.BOTTOM).chamfer(
                1.5,
                edges=Edges.VERTICAL,
            )
        )
        self.assertIsInstance(model.root, ChamferIR)
        self.assertEqual(model.root.edges, ParallelEdgeSetIR("Z"))


if __name__ == "__main__":
    unittest.main()
