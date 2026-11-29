"""Mitcad Sketch/Revolve lowering starts at semantic IR."""
import unittest

from scpf.backends.mitcad import compile_ir
from scpf.compiler import ModelError
from scpf.core import Parameter
from scpf.ir import (
    AxisLineIR,
    ModelIR,
    ParameterIR,
    PlaneIR,
    PolygonProfileIR,
    RegionIR,
    RevolveIR,
    RoundedRectangleProfileIR,
    SketchIR,
    SketchLengthDimensionIR,
    SketchLineIR,
    SketchOrientationConstraintIR,
    SketchPointIR,
    SketchRelationsIR,
    SlotProfileIR,
)


class MitcadSketchLoweringTests(unittest.TestCase):
    def test_parameterized_polygon_revolve_uses_native_solver_relations(self):
        radius = Parameter("radius", 4)
        length = Parameter("length", 10)
        sweep = Parameter("sweep", 360)
        points = (
            (0, 0),
            (0, radius),
            (length, radius),
            (length, 0),
        )
        relations = SketchRelationsIR(
            points=tuple(SketchPointIR(point) for point in points),
            lines=(
                SketchLineIR(0, 1),
                SketchLineIR(1, 2),
                SketchLineIR(2, 3),
                SketchLineIR(3, 0),
            ),
            constraints=(
                SketchOrientationConstraintIR(0, "vertical"),
                SketchOrientationConstraintIR(1, "horizontal"),
                SketchOrientationConstraintIR(2, "vertical"),
                SketchOrientationConstraintIR(3, "horizontal"),
            ),
            dimensions=(
                SketchLengthDimensionIR(0, radius),
                SketchLengthDimensionIR(1, length),
            ),
        )
        model = ModelIR(
            root=RevolveIR(
                sketch=SketchIR(
                    name="RadialProfile",
                    plane=PlaneIR("XZ"),
                    profiles=(PolygonProfileIR(points=points),),
                    relations=relations,
                ),
                region=RegionIR(outer=0),
                axis=AxisLineIR("X"),
                angle=sweep,
            ),
            parameters=(
                ParameterIR("radius", 4),
                ParameterIR("length", 10),
                ParameterIR("sweep", 360, ("angle",)),
            ),
        )

        document = compile_ir(model, "NativeRevolve")
        self.assertEqual(
            [(row["name"], row["unit"]) for row in document["commands"][:3]],
            [
                ("radius", "mm"),
                ("length", "mm"),
                ("sweep", "deg"),
            ],
        )
        self.assertEqual(
            document["commands"][2]["expression"],
            "360 deg",
        )
        sketch = document["commands"][-2]["def"]
        revolve = document["commands"][-1]["def"]
        self.assertEqual(sketch["type"], "sketch")
        self.assertEqual(
            [row["type"] for row in sketch["constraints"]],
            ["vertical", "horizontal", "vertical", "horizontal"],
        )
        self.assertEqual(
            [row["value"] for row in sketch["dimensions"]],
            ["radius", "length"],
        )
        self.assertEqual(revolve["type"], "revolve")
        self.assertEqual(revolve["axis"], "x")
        self.assertEqual(
            revolve["extent"],
            {"type": "angle", "angle": "sweep"},
        )
        self.assertEqual(revolve["operation"], "new_body")



    def test_symmetric_revolve_fails_closed_at_backend_boundary(self):
        model = ModelIR(
            root=RevolveIR(
                sketch=SketchIR(
                    name="Symmetric",
                    plane=PlaneIR("XZ"),
                    profiles=(
                        PolygonProfileIR(
                            points=((0, 0), (0, 4), (8, 4), (8, 0)),
                        ),
                    ),
                ),
                region=RegionIR(outer=0),
                axis=AxisLineIR("X"),
                angle=140,
                direction="symmetric",
            ),
            parameters=(),
        )
        with self.assertRaises(ModelError):
            compile_ir(model, "Symmetric")


    def test_unqualified_profile_families_fail_closed(self):
        profiles = (
            RoundedRectangleProfileIR(20, 12, 2),
            SlotProfileIR(
                "center_to_center",
                ((-8, 0), (8, 0)),
                4,
            ),
        )
        for profile in profiles:
            with self.subTest(profile=type(profile).__name__):
                model = ModelIR(
                    root=RevolveIR(
                        sketch=SketchIR(
                            name="Unsupported",
                            plane=PlaneIR("XZ"),
                            profiles=(profile,),
                        ),
                        region=RegionIR(outer=0),
                        axis=AxisLineIR("X"),
                        angle=180,
                    ),
                    parameters=(),
                )
                with self.assertRaises(ModelError):
                    compile_ir(model, "Unsupported")

if __name__ == "__main__":
    unittest.main()
