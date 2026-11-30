"""SolidCraft hole-family lowering starts at semantic IR."""
import unittest

from scpf.backends.solidcraft import compile_ir
from scpf.compiler import ModelError
from scpf.ir import (
    AnchoredCylinderIR,
    BossFeatureIR,
    BoxIR,
    CircleProfileIR,
    CylinderIR,
    ExtrudeIR,
    FeaturePlacementIR,
    FeatureRefIR,
    FaceSetIR,
    HoleIR,
    LipFeatureIR,
    ModelIR,
    PlacementIR,
    PlaneIR,
    PlasticFeatureIR,
    RectangularPatternIR,
    RegionIR,
    RestFeatureIR,
    ShellIR,
    SnapFitFeatureIR,
    SketchEntityGraphIR,
    SketchIR,
    SketchSupportIR,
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

    def test_anchored_cylinder_after_patterned_attached_cut_keeps_base_datum(self):
        target = PlacementIR(
            primitive=BoxIR(80, 50, 8),
            point=(0, 0, 0),
            anchor=(0, 0, -1),
            explicit=False,
        )
        profile = CircleProfileIR(diameter=8)
        sketch = SketchIR(
            name="Holes",
            plane=PlaneIR("XY"),
            profiles=(profile,),
            support=SketchSupportIR(target=target, parent="top"),
            graph=SketchEntityGraphIR(entities=(profile,)),
        )
        cut = ExtrudeIR(
            sketch=sketch,
            regions=(RegionIR(outer=0),),
            distance=None,
            direction="positive",
            operation="cut",
            target=target,
            through_all=True,
        )
        patterned = RectangularPatternIR(
            base=cut,
            sources=(FeatureRefIR(path=("root",)),),
            direction1=(1.0, 0.0, 0.0),
            count1=2,
            spacing1=56,
        )
        node = AnchoredCylinderIR(
            target=patterned,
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
            "PatternedPlate",
        )

        cylinder = [
            row for row in document["commands"]
            if row["command"] == "solid.cylinder"
        ][-1]
        self.assertEqual(cylinder["params"]["base"], [0, 0, 8])
        self.assertEqual(cylinder["params"]["operation"], "join")

    def test_anchored_hole_uses_current_joined_top_surface(self):
        plate = PlacementIR(
            primitive=BoxIR(80, 50, 8),
            point=(0, 0, 0),
            anchor=(0, 0, -1),
            explicit=False,
        )
        bossed = AnchoredCylinderIR(
            target=plate,
            cylinder=CylinderIR(height=14, diameter=24, axis="Z"),
            placement=FeaturePlacementIR(
                mode="anchored",
                parent_anchor="top",
                child_anchor="bottom",
                offset=(0, 0),
            ),
            operation="join",
        )
        root = HoleIR(
            target=bossed,
            placement=FeaturePlacementIR(
                mode="anchored",
                parent_anchor="top",
                child_anchor="bottom",
                offset=(0, 0),
            ),
            hole_type="simple",
            diameter=12,
        )

        commands = compile_ir(
            ModelIR(root=root, parameters=()),
            "SamplePlate",
        )["commands"]

        hole = [row for row in commands if row["command"] == "solid.hole"][-1]
        self.assertEqual(
            hole["params"],
            {
                "position": [0, 0, 22],
                "diameter": 12,
                "targets": ["SamplePlate"],
            },
        )
        self.assertFalse(any(
            row["command"] == "sketch.create"
            and row["params"].get("name") == "Hole"
            for row in commands
        ))

    def test_anchored_hole_outside_joined_cylinder_keeps_plate_top(self):
        plate = PlacementIR(
            primitive=BoxIR(80, 50, 8),
            point=(0, 0, 0),
            anchor=(0, 0, -1),
            explicit=False,
        )
        bossed = AnchoredCylinderIR(
            target=plate,
            cylinder=CylinderIR(height=14, diameter=24, axis="Z"),
            placement=FeaturePlacementIR(
                mode="anchored",
                parent_anchor="top",
                child_anchor="bottom",
                offset=(0, 0),
            ),
            operation="join",
        )
        root = HoleIR(
            target=bossed,
            placement=FeaturePlacementIR(
                mode="anchored",
                parent_anchor="top",
                child_anchor="bottom",
                offset=(20, 0),
            ),
            hole_type="simple",
            diameter=6,
            depth_mode="distance",
            depth=4,
        )

        commands = compile_ir(
            ModelIR(root=root, parameters=()),
            "SamplePlate",
        )["commands"]

        hole = [row for row in commands if row["command"] == "solid.hole"][-1]
        self.assertEqual(hole["params"]["position"], [20, 0, 8])
        self.assertEqual(hole["params"]["depth"], 4)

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


class SolidCraftPlasticFeatureLoweringTests(unittest.TestCase):
    def test_lip_lowers_from_semantic_ir_to_native_plastic_lip(self):
        target = ShellIR(
            base=PlacementIR(
                primitive=BoxIR(50, 40, 20),
                point=(0, 0, 0),
                anchor=(0, 0, -1),
                explicit=False,
            ),
            thickness=3,
            open_faces=FaceSetIR(("top",)),
        )
        root = PlasticFeatureIR(
            target=target,
            placement=absolute((0, -18.5, 20)),
            feature=LipFeatureIR(width=2, height=3),
        )

        commands = compile_ir(
            ModelIR(root=root, parameters=()),
            "LipCase",
        )["commands"]
        lip = next(
            row for row in commands
            if row["command"] == "plastic.lip"
        )
        self.assertEqual(
            lip["params"],
            {
                "face": [0, -18.5, 20],
                "width": 2,
                "height": 3,
                "body": "LipCase",
            },
        )

    def test_snap_fit_lowers_from_semantic_ir_to_native_plastic_snap_fit(self):
        target = PlacementIR(
            primitive=BoxIR(40, 40, 4),
            point=(0, 0, 0),
            anchor=(0, 0, -1),
            explicit=False,
        )
        root = PlasticFeatureIR(
            target=target,
            placement=absolute((0, 0, 4)),
            feature=SnapFitFeatureIR(
                length=15,
                thickness=1.5,
                width=6,
                catch_depth=1,
                catch_length=3,
                hook=(1, 0, 0),
            ),
        )

        commands = compile_ir(
            ModelIR(root=root, parameters=()),
            "SnapFitPlate",
        )["commands"]
        snap_fit = next(
            row for row in commands
            if row["command"] == "plastic.snap_fit"
        )
        self.assertEqual(
            snap_fit["params"],
            {
                "position": [0, 0, 4],
                "hook": [1, 0, 0],
                "length": 15,
                "thickness": 1.5,
                "width": 6,
                "catch_depth": 1,
                "catch_length": 3,
                "body": "SnapFitPlate",
            },
        )

    def test_rest_lowers_from_semantic_ir_to_native_plastic_rest(self):
        target = PlacementIR(
            primitive=BoxIR(60, 60, 3),
            point=(0, 0, 0),
            anchor=(0, 0, -1),
            explicit=False,
        )
        root = PlasticFeatureIR(
            target=target,
            placement=absolute((0, 0, 3)),
            feature=RestFeatureIR(
                width=10,
                height=4,
                length=20,
                along=(1, 0, 0),
            ),
        )

        commands = compile_ir(
            ModelIR(root=root, parameters=()),
            "RestPlate",
        )["commands"]
        rest = next(
            row for row in commands
            if row["command"] == "plastic.rest"
        )
        self.assertEqual(
            rest["params"],
            {
                "position": [0, 0, 3],
                "width": 10,
                "height": 4,
                "body": "RestPlate",
                "length": 20,
                "along": [1, 0, 0],
            },
        )

    def test_boss_lowers_from_semantic_ir_to_native_plastic_boss(self):
        target = PlacementIR(
            primitive=BoxIR(50, 40, 8),
            point=(0, 0, 0),
            anchor=(0, 0, -1),
            explicit=False,
        )
        root = PlasticFeatureIR(
            target=target,
            placement=absolute((0, 0, 8)),
            feature=BossFeatureIR(
                diameter=10,
                height=8,
                hole_diameter=3,
                direction=(0, 0, 1),
            ),
        )

        commands = compile_ir(
            ModelIR(root=root, parameters=()),
            "BossPlate",
        )["commands"]
        boss = next(
            row for row in commands
            if row["command"] == "plastic.boss"
        )
        self.assertEqual(
            boss["params"],
            {
                "position": [0, 0, 8],
                "diameter": 10,
                "height": 8,
                "body": "BossPlate",
                "hole_diameter": 3,
                "direction": [0, 0, 1],
            },
        )



if __name__ == "__main__":
    unittest.main()
