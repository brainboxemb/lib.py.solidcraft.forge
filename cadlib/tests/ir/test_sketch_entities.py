"""OO connected-Sketch authoring -> semantic graph IR contracts."""
import unittest

from scpf import Sketch
from scpf.ir import ExtrudeIR, SketchChainIR, normalize_shape


class SketchEntityAuthoringIRTests(unittest.TestCase):
    def test_closed_connected_profile_becomes_semantic_chain(self):
        with Sketch(name="Connected", plane="XY") as sketch:
            profile = sketch.profile(start=(0, 0))
            profile.line_to((20, 0))
            profile.arc_through_to((20, 20), through=(30, 10))
            profile.line_to((0, 20))
            profile.line_to((0, 0))
            profile.close()

        model = normalize_shape(sketch.extrude(5))
        self.assertIsInstance(model.root, ExtrudeIR)
        self.assertIsNotNone(model.root.sketch.graph)
        chain = model.root.sketch.graph.entities[0]
        self.assertIsInstance(chain, SketchChainIR)
        self.assertTrue(chain.closed)


if __name__ == "__main__":
    unittest.main()
