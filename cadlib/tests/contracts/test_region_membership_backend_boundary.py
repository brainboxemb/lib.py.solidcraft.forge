"""Cross-backend contract for invalid semantic region membership."""
import unittest

from scpf.backends.mitcad import compile_ir as compile_mitcad_ir
from scpf.backends.solidcraft import compile_ir as compile_solidcraft_ir
from scpf.compiler import ModelError
from scpf.ir import (
    CircleProfileIR,
    ExtrudeIR,
    ModelIR,
    PlaneIR,
    RegionIR,
    SketchIR,
)


def model(name, profiles, region):
    return ModelIR(
        root=ExtrudeIR(
            sketch=SketchIR(
                name=name,
                plane=PlaneIR("XY"),
                profiles=profiles,
            ),
            regions=(region,),
            distance=20,
            direction="positive",
        ),
        parameters=(),
    )


class RegionMembershipBackendContracts(unittest.TestCase):
    def test_backends_reject_invalid_profile_membership_before_native_execution(self):
        cases = (
            model(
                "MissingHole",
                (
                    CircleProfileIR(diameter=10),
                    CircleProfileIR(diameter=8),
                ),
                RegionIR(outer=0, holes=(2,)),
            ),
            model(
                "InsideOut",
                (
                    CircleProfileIR(diameter=8),
                    CircleProfileIR(diameter=10),
                ),
                RegionIR(outer=0, holes=(1,)),
            ),
            model(
                "SkippedBoundary",
                (
                    CircleProfileIR(diameter=10),
                    CircleProfileIR(diameter=8),
                    CircleProfileIR(diameter=6),
                ),
                RegionIR(outer=0, holes=(2,)),
            ),
        )
        for semantic in cases:
            for compiler in (compile_solidcraft_ir, compile_mitcad_ir):
                with self.subTest(
                    name=semantic.root.sketch.name,
                    compiler=compiler.__module__,
                ):
                    with self.assertRaises(ModelError):
                        compiler(semantic, semantic.root.sketch.name)



    def test_valid_nested_profile_memberships_lower_on_both_backends(self):
        semantic = model(
            "ThreeCircles",
            (
                CircleProfileIR(diameter=10),
                CircleProfileIR(diameter=8),
                CircleProfileIR(diameter=6),
            ),
            RegionIR(outer=0, holes=(1,)),
        )
        solidcraft = compile_solidcraft_ir(semantic, "ThreeCircles")
        mitcad = compile_mitcad_ir(semantic, "ThreeCircles")

        solid_extrude = next(
            row for row in solidcraft["commands"]
            if row["command"] == "solid.extrude"
        )
        self.assertEqual(
            solid_extrude["params"]["profiles"],
            [{"point": [4.5, 0.0]}],
        )
        self.assertTrue(solid_extrude["params"]["exact_regions"])

        mitcad_extrude = mitcad["commands"][-1]["def"]
        self.assertEqual(
            mitcad_extrude["profiles"],
            [{"sketch": {"ref": "sk.uid"}, "point": [4.5, 0.0]}],
        )

if __name__ == "__main__":
    unittest.main()
