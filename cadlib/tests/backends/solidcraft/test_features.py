"""SolidCraft hole-family lowering starts at semantic IR."""
import unittest

from scpf.backends.solidcraft import compile_ir
from scpf.compiler import ModelError
from scpf.ir import (
    AnchoredCylinderIR,
    BoxIR,
    CylinderIR,
    FeaturePlacementIR,
    HoleIR,
    ModelIR,
    PlacementIR,
)


def absolute(point):
    return FeaturePlacementIR(mode="absolute", point=point)


class SolidCraftHoleLoweringTests(unittest.TestCase):
    def test_anchored_cylinder_join_uses_target_relative_base(self):
        target = PlacementIR(
            primitive=BoxIR(80, 50, 8),
            point=(0, 0, 0),
            anchor=(0, 0, -1),
            explicit=False,
        )
        node = AnchoredCylinderIR(
            target=target,
            cylinder=CylinderIR(height=14, diameter=24, axis="Z"),
            placement=FeaturePlacementIR(
                mode="anchored",
                parent_anchor="top",
                child_anchor="bottom",
                offset=(0, 0),
            ),
            operation="join",
        )
        document = compile_ir(
            ModelIR(root=node, parameters=()),
            "Plate",
        )
        cylinder = next(
            row for row in document["commands"]
            if row["command"] == "solid.cylinder"
        )
        self.assertEqual(cylinder["params"]["base"], [0, 0, 8])
        self.assertEqual(cylinder["params"]["operation"], "join")
        self.assertEqual(cylinder["params"]["targets"], ["Plate"])

    def test_hole_family_lowers_one_to_one_to_native_hole(self):
        body = PlacementIR(
            primitive=BoxIR(120, 40, 12),
            point=(0, 0, 0),
            anchor=(0, 0, -1),
            explicit=False,
        )
        holes = (
            dict(
                hole_type="simple",
                diameter=6,
                direction=(0, 0, -1),
            ),
            dict(
                hole_type="counterbore",
                diameter=6,
                direction=(0, 0, -1),
                counterbore_diameter=12,
                counterbore_depth=4,
            ),
            dict(
                hole_type="countersink",
                diameter=6,
                direction=(0, 0, -1),
                countersink_diameter=12,
                countersink_angle=90,
            ),
            dict(
                hole_type="threaded",
                diameter=5,
                direction=(0, 0, -1),
                thread="M6",
                thread_depth=10,
                modeled=True,
                ease_out="short",
            ),
        )
        for x, spec in zip((-45, -15, 15, 45), holes):
            body = HoleIR(
                target=body,
                placement=absolute((x, 0, 12)),
                **spec,
            )

        commands = compile_ir(ModelIR(root=body, parameters=()), "HoleFamily")[
            "commands"
        ]
        native = [
            row["params"]
            for row in commands
            if row["command"] == "solid.hole"
        ]
        self.assertEqual(len(native), 4)
        self.assertEqual(
            [row.get("type", "simple") for row in native],
            ["simple", "counterbore", "countersink", "simple"],
        )
        self.assertEqual(native[1]["cb_diameter"], 12)
        self.assertEqual(native[1]["cb_depth"], 4)
        self.assertEqual(native[2]["cs_diameter"], 12)
        self.assertEqual(native[2]["cs_angle"], 90)
        self.assertEqual(native[3]["thread"], "M6")
        self.assertEqual(native[3]["thread_depth"], 10)
        self.assertTrue(native[3]["modeled"])
        self.assertEqual(native[3]["ease_out"], "short")

    def test_side_face_anchored_hole_fails_closed_at_backend_boundary(self):
        base = PlacementIR(
            primitive=BoxIR(40, 30, 10),
            point=(0, 0, 0),
            anchor=(0, 0, 0),
            explicit=False,
        )
        root = HoleIR(
            target=base,
            placement=FeaturePlacementIR(
                mode="anchored",
                parent_anchor="left",
                child_anchor="bottom",
                offset=(0, 0),
            ),
            hole_type="simple",
            diameter=4,
        )
        with self.assertRaisesRegex(
            ModelError,
            "TOP or BOTTOM",
        ):
            compile_ir(ModelIR(root=root, parameters=()), "Plate")

    def test_threaded_hole_preserves_cosmetic_vs_modeled_intent(self):
        base = PlacementIR(
            primitive=BoxIR(30, 30, 12),
            point=(0, 0, 0),
            anchor=(0, 0, -1),
            explicit=False,
        )
        cases = (
            (False, False),
            (True, True),
        )
        for modeled, expected_modeled in cases:
            with self.subTest(modeled=modeled):
                root = HoleIR(
                    target=base,
                    placement=absolute((0, 0, 12)),
                    hole_type="threaded",
                    diameter=5,
                    thread="M6",
                    modeled=modeled,
                    direction=(0, 0, -1),
                )
                params = [
                    row["params"]
                    for row in compile_ir(
                        ModelIR(root=root, parameters=()),
                        "Threaded",
                    )["commands"]
                    if row["command"] == "solid.hole"
                ][0]
                self.assertEqual(params["thread"], "M6")
                self.assertEqual(params.get("modeled", False), expected_modeled)


if __name__ == "__main__":
    unittest.main()
