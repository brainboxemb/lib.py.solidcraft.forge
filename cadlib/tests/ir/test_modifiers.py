"""OO modifier authoring -> semantic IR contracts."""
import unittest

from scpf import Anchor, Axis, Box, Edges, Parameter
from scpf.ir import (
    ChamferIR,
    FilletIR,
    ParallelEdgeSetIR,
    PlacementIR,
    SolidTransformIR,
    normalize_shape,
)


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


    def test_rigid_transform_is_one_semantic_history_feature(self):
        offset = Parameter("offset", 30)
        angle = Parameter("angle", 25)
        model = normalize_shape(
            Box(40, 12, 10).transform(
                translate=(offset, 20, 5),
                axis=Axis.Z,
                angle=angle,
                origin=(0, 0, 0),
            )
        )
        self.assertIsInstance(model.root, SolidTransformIR)
        self.assertIsInstance(model.root.base, PlacementIR)
        self.assertEqual(model.root.translation, (offset, 20, 5))
        self.assertEqual(model.root.axis, (0.0, 0.0, 1.0))
        roles = {parameter.name: parameter.roles for parameter in model.parameters}
        self.assertEqual(roles["offset"], ("length",))
        self.assertEqual(roles["angle"], ("angle",))


if __name__ == "__main__":
    unittest.main()
