"""SolidCraft AssemblyIR lowering starts at persisted semantic design."""
from dataclasses import replace
import unittest

from scpf.assembly_ir import (
    AnchorFrameIR,
    AnchorReferenceIR,
    AssemblyIR,
    ComponentDrawingIR,
    DrawingViewIR,
    ExplodedMoveIR,
    ExplodedViewIR,
    OccurrencePlacementIR,
)
from scpf.backends import get_backend
from scpf.backends.solidcraft.assembly import compile_configured_ir, compile_ir
from scpf.ir import ParameterDriveIR, dumps_semantic_design

from .._support import persisted_design


class SolidCraftAssemblyIRLoweringTests(unittest.TestCase):
    def test_persisted_assembly_lowers_without_authoring_reconstruction(self):
        design = persisted_design("assembly_pair")
        self.assertIsInstance(design, AssemblyIR)
        before = dumps_semantic_design(design)

        first = compile_ir(design, "AssemblyPair")
        second = compile_ir(design, "AssemblyPair")

        self.assertEqual(second, first)
        self.assertEqual(dumps_semantic_design(design), before)
        self.assertEqual(first["format"], "scpf-replay")

        commands = first["commands"]
        names = [row["command"] for row in commands]
        self.assertIn("component.create", names)
        self.assertIn("occurrence.copy", names)
        self.assertIn("occurrence.move", names)
        self.assertIn("joint.create", names)
        self.assertNotIn("browser.visibility", names)

        joint = next(row for row in commands if row["command"] == "joint.create")
        self.assertEqual(joint["params"]["type"], "rigid")
        self.assertTrue(str(joint["params"]["a"]["occurrence"]).startswith("$"))
        self.assertTrue(str(joint["params"]["b"]["occurrence"]).startswith("$"))

    def test_persisted_presentation_lowers_without_authoring_objects(self):
        design = persisted_design("assembly_pair")
        design = replace(
            design,
            drawings=(
                ComponentDrawingIR(
                    name="Persisted drawing",
                    target="occurrence_2",
                    template="iso-a4-part",
                    sheet_name="Sheet 1",
                    pdf_path="drawings/Persisted-drawing.pdf",
                    views=(
                        (
                            "iso",
                            DrawingViewIR(
                                at=(210.0, 120.0),
                                visual_style="shaded",
                            ),
                        ),
                    ),
                ),
            ),
            exploded_views=(
                ExplodedViewIR(
                    name="Service",
                    moves=(
                        ExplodedMoveIR(
                            occurrence="occurrence_2",
                            translation=(0.0, 25.0, 5.0),
                        ),
                    ),
                ),
            ),
            exploded_display="Service",
            exploded_display_set=True,
        )
        before = dumps_semantic_design(design)

        document = compile_ir(design, "AssemblyPresentation")

        self.assertEqual(dumps_semantic_design(design), before)
        commands = document["commands"]
        explode = next(
            row for row in commands
            if row["command"] == "explode.create"
        )
        self.assertEqual(
            explode["params"]["moves"],
            [
                {
                    "occurrence": "$right",
                    "translate": [0.0, 25.0, 5.0],
                }
            ],
        )
        self.assertEqual(
            next(
                row for row in commands
                if row["command"] == "explode.show"
            )["params"],
            {"view": "Service"},
        )

        drawing = next(
            row for row in commands
            if row["command"] == "drawing.create"
        )
        self.assertEqual(drawing["params"]["name"], "Persisted drawing")
        sheet = next(
            row for row in commands
            if row["command"] == "drawing.sheet.set"
        )
        self.assertEqual(
            sheet["params"]["documents"]["component"],
            "$component_1",
        )
        self.assertEqual(
            document["artifacts"]["drawings"][0]["pdf"],
            "drawings/Persisted-drawing.pdf",
        )

    def test_standard_anchor_lowering_uses_persisted_bounds(self):
        design = persisted_design("assembly_pair")
        definition = design.definitions[0]
        self.assertEqual(
            definition.bounds,
            ((-20, 20), (-15, 15), (0, 10)),
        )

        document = compile_ir(design, "AssemblyPair")
        joint = next(
            row for row in document["commands"]
            if row["command"] == "joint.create"
        )
        self.assertEqual(joint["params"]["a"]["face"], [20, 0.0, 5.0])
        self.assertEqual(joint["params"]["b"]["face"][0], 40.0)


    def test_standard_corner_to_anchorframe_emits_explicit_clocking(self):
        design = persisted_design("assembly_pair")
        relationship = replace(
            design.relationships[0],
            parent_anchor=AnchorReferenceIR(
                "standard",
                "front_top_left",
            ),
            child_anchor=AnchorReferenceIR(
                "frame",
                AnchorFrameIR(
                    origin=(0, 0, 0),
                    z=(0, 0, 1),
                    x=(1, 0, 0),
                ),
            ),
        )
        design = replace(
            design,
            relationships=(relationship,),
        )

        document = compile_ir(design, "CornerToAnchorFrame")
        joint = next(
            row["params"]
            for row in document["commands"]
            if row["command"] == "joint.create"
        )

        self.assertEqual(
            joint["a"]["corner"],
            [-20, -15, 10],
        )
        self.assertEqual(
            joint["a"]["z"],
            [0.0, -1.0, 0.0],
        )
        self.assertEqual(
            joint["a"]["x"],
            [0.0, 0.0, -1.0],
        )
        self.assertEqual(
            joint["b"]["z"],
            [0, 0, 1],
        )
        self.assertEqual(
            joint["b"]["x"],
            [1, 0, 0],
        )

    def test_configured_presentation_uses_one_semantic_backend_path(self):
        configured = persisted_design("configured_assembly")
        presented = replace(
            configured,
            design=replace(
                configured.design,
                drawings=(
                    ComponentDrawingIR(
                        name="Configured drawing",
                        target="occurrence_2",
                        template="iso-a4-part",
                        sheet_name="Sheet 1",
                        pdf_path="drawings/Configured-drawing.pdf",
                    ),
                ),
                exploded_views=(
                    ExplodedViewIR(
                        name="Configured service",
                        moves=(
                            ExplodedMoveIR(
                                occurrence="occurrence_2",
                                translation=(0.0, 20.0, 0.0),
                            ),
                        ),
                    ),
                ),
            ),
        )

        document = compile_configured_ir(
            presented,
            "ConfiguredPresentation",
        )
        kinds = [row["command"] for row in document["commands"]]
        self.assertIn("config.configure", kinds)
        self.assertIn("drawing.create", kinds)
        self.assertIn("explode.create", kinds)
        self.assertEqual(
            document["artifacts"]["drawings"][0]["name"],
            "Configured drawing",
        )

    def test_persisted_configured_assembly_lowers_without_authoring_graph(self):
        design = persisted_design("configured_assembly")
        direct = compile_configured_ir(design, "ConfiguredAssembly")
        via_adapter, _dependencies = get_backend("solidcraft").compile_design(
            design,
            "ConfiguredAssembly",
        )
        self.assertEqual(via_adapter, direct)

        commands = direct["commands"]
        configure = next(
            row for row in commands
            if row["command"] == "config.configure"
        )
        self.assertEqual(configure["params"], {"params": ["spacing"]})

        rows = [
            row for row in commands
            if row["command"] == "config.row"
        ]
        self.assertEqual(
            [row["params"]["name"] for row in rows],
            ["Default", "Normal", "Wide"],
        )
        self.assertEqual(
            rows[1]["params"]["values"],
            {"param:spacing": "60"},
        )
        self.assertEqual(
            rows[2]["params"]["values"],
            {"param:spacing": "80"},
        )
        self.assertEqual(commands[-1]["command"], "config.table")


    def _rotated_attachment_design(self, *, child_anchor):
        design = persisted_design("assembly_pair")
        frame = AnchorFrameIR(
            origin=(20, 0, 5),
            z=(1, 0, 0),
            x=(0, 0, 1),
        )
        definition = replace(
            design.definitions[0],
            anchors=(("mount", frame),),
        )
        child = replace(
            design.occurrences[1],
            placement=OccurrencePlacementIR(
                (60, 0, 0),
                rotation_axis=(0.0, 0.0, 1.0),
                rotation_angle=90.0,
            ),
        )
        relationship = replace(
            design.relationships[0],
            parent_anchor=AnchorReferenceIR("named", "mount"),
            child_anchor=child_anchor,
        )
        return replace(
            design,
            definitions=(definition,),
            occurrences=(design.occurrences[0], child),
            relationships=(relationship,),
        )

    def test_rotated_anchorframe_attachment_uses_native_origin_before_move(self):
        design = self._rotated_attachment_design(
            child_anchor=AnchorReferenceIR("named", "mount"),
        )
        document = compile_ir(design, "RotatedAnchorAttachment")
        commands = document["commands"]

        origin_index = next(
            index for index, row in enumerate(commands)
            if row["command"] == "joint.origin"
        )
        move_index = next(
            index for index, row in enumerate(commands)
            if row["command"] == "occurrence.move"
            and row["params"].get("axis") == [0.0, 0.0, 1.0]
        )
        joint_index = next(
            index for index, row in enumerate(commands)
            if row["command"] == "joint.create"
        )

        self.assertLess(origin_index, move_index)
        self.assertLess(move_index, joint_index)
        origin = commands[origin_index]
        self.assertEqual(origin["params"]["point"], [20, 0, 5])
        self.assertEqual(origin["params"]["z"], [1, 0, 0])
        self.assertEqual(origin["params"]["x"], [0, 0, 1])

        move = commands[move_index]
        self.assertEqual(move["params"]["translate"], [60, 0, 0])
        self.assertEqual(move["params"]["angle"], "90 deg")

        joint = commands[joint_index]
        self.assertEqual(
            joint["params"]["b"],
            "__scpf_rotated_attach_1_child",
        )

    def test_rotated_standard_anchor_attachment_still_fails_closed(self):
        design = self._rotated_attachment_design(
            child_anchor=AnchorReferenceIR("standard", "left"),
        )
        with self.assertRaisesRegex(
            Exception,
            "requires an AnchorFrame on the rotated child occurrence",
        ):
            compile_ir(design, "RotatedStandardAnchorAttachment")

    def test_configured_assembly_drive_lowers_from_semantic_ir(self):
        design = persisted_design("configured_assembly")
        configured = replace(
            design,
            configuration=replace(
                design.configuration,
                drives=(
                    ParameterDriveIR(
                        "Installed",
                        "spacing",
                        "72 mm",
                    ),
                ),
            ),
        )

        document = compile_configured_ir(
            configured,
            "ConfiguredAssembly",
        )
        rule = next(
            row["params"]["rule"]
            for row in document["commands"]
            if row["command"] == "config.rule"
        )
        self.assertEqual(rule["name"], "Installed")
        self.assertEqual(
            rule["effect"],
            {
                "type": "drive_parameter",
                "parameter": "spacing",
                "expression": "72 mm",
            },
        )


if __name__ == "__main__":
    unittest.main()
