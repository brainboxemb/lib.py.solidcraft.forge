"""SolidCraft Revolve lowering starts at semantic IR."""
import unittest

from scpf.core import Parameter
from scpf.backends.solidcraft import compile_ir
from scpf.ir import (
    AxisLineIR,
    BoxIR,
    ModelIR,
    ParameterIR,
    PlacementIR,
    PlaneIR,
    PolygonProfileIR,
    RegionIR,
    RevolveIR,
    SketchEntityGraphIR,
    SketchIR,
)


def profile(name="Profile", *, plane=None, points=None):
    polygon = PolygonProfileIR(
        points=points or ((0, 0), (0, 4), (8, 4), (8, 0)),
    )
    return SketchIR(
        name=name,
        plane=plane or PlaneIR("XZ"),
        profiles=(polygon,),
        graph=SketchEntityGraphIR(entities=(polygon,)),
    )


class SolidCraftRevolveLoweringTests(unittest.TestCase):
    def test_fixed_vector_axis_lowers_as_native_origin_and_direction(self):
        node = RevolveIR(
            sketch=profile(
                "DiagonalAxis",
                plane=PlaneIR("XY"),
                points=((12, -5), (16, -5), (16, 5), (12, 5)),
            ),
            region=RegionIR(outer=0),
            axis=AxisLineIR(
                direction=(1.0, 1.0, 0.0),
                origin=(0, 0, 0),
            ),
            angle=90,
        )
        document = compile_ir(
            ModelIR(root=node, parameters=()),
            "DiagonalRevolve",
        )
        revolve = document["commands"][-1]
        self.assertEqual(revolve["command"], "solid.revolve")
        self.assertEqual(
            revolve["params"]["axis"],
            {
                "origin": [0, 0, 0],
                "dir": [1.0, 1.0, 0.0],
            },
        )

    def test_symmetric_revolve_uses_native_direction(self):
        document = compile_ir(
            ModelIR(
                root=RevolveIR(
                    sketch=profile(),
                    region=RegionIR(outer=0),
                    axis=AxisLineIR("X"),
                    angle=140,
                    direction="symmetric",
                ),
                parameters=(),
            ),
            "SymmetricRevolve",
        )
        command = document["commands"][-1]
        self.assertEqual(command["command"], "solid.revolve")
        self.assertEqual(command["params"]["direction"], "symmetric")
        self.assertEqual(command["params"]["angle"], 140)

    def test_shifted_axis_cut_is_one_native_revolve_feature(self):
        axis_x = Parameter("axis_x", 8)
        target = PlacementIR(
            primitive=BoxIR(80, 46, 10),
            point=(0, 0, 0),
            anchor=(0, 0, 0),
            explicit=False,
        )
        node = RevolveIR(
            sketch=profile(
                "PassThrough",
                plane=PlaneIR("XY"),
                points=((12, -5), (16, -5), (16, 5), (12, 5)),
            ),
            region=RegionIR(outer=0),
            axis=AxisLineIR("Y", origin=(axis_x, 0, 0)),
            angle=360,
            operation="cut",
            target=target,
        )
        document = compile_ir(
            ModelIR(
                root=node,
                parameters=(ParameterIR("axis_x", 8),),
            ),
            "ShiftedRevolveCut",
        )
        revolve = document["commands"][-1]
        self.assertEqual(revolve["command"], "solid.revolve")
        self.assertEqual(revolve["params"]["operation"], "cut")
        self.assertEqual(
            revolve["params"]["axis"],
            {
                "origin": ["axis_x", 0, 0],
                "dir": [0.0, 1.0, 0.0],
            },
        )
        self.assertEqual(
            revolve["params"]["targets"],
            ["ShiftedRevolveCut"],
        )


if __name__ == "__main__":
    unittest.main()
