"""OO Sketch.revolve authoring -> semantic IR contracts."""
import unittest

from scpf import Axis, Parameter, Polygon2D, Sketch
from scpf.ir import AxisLineIR, PolygonProfileIR, RegionIR, RevolveIR, normalize_shape


class RevolveAuthoringIRTests(unittest.TestCase):
    def test_parameterized_polygon_revolve_keeps_axis_and_dependencies(self):
        radius = Parameter("radius", 4)
        length = Parameter("length", 10)
        sweep = Parameter("sweep", 270)
        with Sketch(name="Radial", plane="XZ") as sketch:
            Polygon2D(
                [(0, 0), (0, radius), (length, radius), (length, 0)],
                plane="XZ",
            )

        model = normalize_shape(sketch.revolve(axis=Axis.X, angle=sweep))
        self.assertIsInstance(model.root, RevolveIR)
        self.assertEqual(
            model.root.axis,
            AxisLineIR(direction="X", origin=(0, 0, 0)),
        )
        self.assertIsInstance(model.root.sketch.profiles[0], PolygonProfileIR)
        self.assertEqual(model.root.region, RegionIR(outer=0))
        self.assertEqual(
            {parameter.name for parameter in model.parameters},
            {"radius", "length", "sweep"},
        )


if __name__ == "__main__":
    unittest.main()
