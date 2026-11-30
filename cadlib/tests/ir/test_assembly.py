"""OO reusable-component/Assembly authoring -> semantic IR contracts."""
import unittest

from scpf import (
    Anchor,
    AnchorFrame,
    Box,
    DrawingView,
    Hole,
    Parameter,
    Placement,
    assembly,
    component,
)
from scpf.assembly_ir import (
    AnchorFrameIR,
    AssemblyAnchorIR,
    AssemblyIR,
    ComponentDefinitionIR,
    ComponentDrawingIR,
    ComponentFeatureRefIR,
    OccurrenceIR,
    OccurrencePlacementIR,
    RelationshipIR,
    ExplodedViewIR,
    component_feature_ref,
    normalize_assembly,
)
from scpf.ir import (
    BoxIR,
    FeatureRefIR,
    PlacementIR,
    dumps_semantic_design,
    loads_semantic_design,
)


@component(include=("width",))
class IRBlock:
    width = 40.0
    depth = 30.0
    height = 10.0

    def build(self):
        return Box(
            self.width,
            self.depth,
            self.height,
            anchor=Anchor.BOTTOM,
        )

    def anchors(self):
        return {
            "mount": AnchorFrame(
                origin=(20, 0, 5),
                z=(1, 0, 0),
                x=(0, 0, 1),
            )
        }


@component
class IRExportedFeatureBlock:
    def build(self):
        return Box(40, 30, 10).fillet(2).export_feature("rounded")


@component
class IRHoleFeatureBlock:
    def build(self):
        body = Box(40, 30, 10, anchor=Anchor.BOTTOM)
        pin = Hole(
            d=5,
            direction=(0, 0, -1),
        ).at(0, 0, 10).export_feature("panel_pin")
        return body - pin


@assembly
class IRPair:
    spacing = 60.0

    def build(self):
        left = IRBlock(name="left")
        right = left.copy(
            name="right",
            placement=Placement(x=self.spacing),
        )
        return (left + right).group("Pair")


class AssemblyAuthoringIRTests(unittest.TestCase):
    def test_definitions_occurrences_and_placement_are_semantic(self):
        spacing = Parameter("spacing", 60)
        first = IRBlock(name="first", placement=Placement(x=spacing))
        second = first.copy(
            name="second",
            placement=Placement(
                x=120,
                rotation=((0, 0, 1), 90),
            ),
        )

        model = normalize_assembly(first + second)
        self.assertIsInstance(model, AssemblyIR)
        self.assertEqual(len(model.definitions), 1)
        self.assertEqual(len(model.occurrences), 2)

        definition = model.definitions[0]
        self.assertIsInstance(definition, ComponentDefinitionIR)
        self.assertEqual(definition.id, "definition_1")
        self.assertIsInstance(definition.model.root, PlacementIR)
        self.assertIsInstance(definition.model.root.primitive, BoxIR)
        self.assertIsInstance(dict(definition.anchors)["mount"], AnchorFrameIR)

        first_ir, second_ir = model.occurrences
        self.assertEqual(first_ir.id, "occurrence_1")
        self.assertEqual(second_ir.id, "occurrence_2")
        self.assertIs(first_ir.placement.position[0], spacing)
        self.assertEqual(
            second_ir.placement,
            OccurrencePlacementIR(
                (120, 0, 0),
                rotation_axis=(0.0, 0.0, 1.0),
                rotation_angle=90.0,
            ),
        )
        self.assertNotIn("$", repr(model))

    def test_exported_feature_keeps_semantic_definition_path(self):
        model = normalize_assembly(IRExportedFeatureBlock(name="block"))
        definition = model.definitions[0]

        self.assertEqual(definition.exported_features, ("rounded",))
        self.assertEqual(
            definition.exported_feature_refs,
            (("rounded", FeatureRefIR(path=("root",))),),
        )

    def test_grouping_and_assembly_anchor_keep_semantic_occurrence_identity(self):
        grouped = normalize_assembly(IRPair())
        self.assertEqual(
            [occurrence.group for occurrence in grouped.occurrences],
            ["Pair", "Pair"],
        )
        self.assertEqual(
            [occurrence.name for occurrence in grouped.occurrences],
            ["left", "right"],
        )
        self.assertEqual(
            [occurrence.id for occurrence in grouped.occurrences],
            ["occurrence_1", "occurrence_2"],
        )

        base = IRBlock(name="base")
        value = (
            base
            + base.copy(
                name="copy",
                placement=Placement(x=60),
            )
        ).with_anchor(
            "front_mount",
            base,
            "mount",
            offset=(2, 3),
        )
        anchored = normalize_assembly(value)
        self.assertEqual(
            anchored.anchors,
            (
                AssemblyAnchorIR(
                    name="front_mount",
                    target="occurrence_1",
                    reference=anchored.anchors[0].reference,
                    offset=(2, 3),
                ),
            ),
        )
        self.assertEqual(anchored.anchors[0].reference.kind, "named")
        self.assertEqual(anchored.anchors[0].reference.value, "mount")

    def test_exported_component_feature_reference_is_definition_level(self):
        first = IRHoleFeatureBlock(name="first")
        second = first.copy(
            name="second",
            placement=Placement(x=60),
        )
        model = normalize_assembly(first + second)

        self.assertEqual(
            model.definitions[0].exported_features,
            ("panel_pin",),
        )
        first_ref = component_feature_ref(
            model,
            "occurrence_1",
            "panel_pin",
        )
        second_ref = component_feature_ref(
            model,
            "occurrence_2",
            "panel_pin",
        )
        self.assertEqual(
            first_ref,
            ComponentFeatureRefIR(
                definition="definition_1",
                name="panel_pin",
            ),
        )
        self.assertEqual(second_ref, first_ref)
        with self.assertRaises(ValueError):
            component_feature_ref(
                model,
                "occurrence_1",
                "missing",
            )

    def test_drawing_and_exploded_state_are_semantic_and_serializable(self):
        first = IRBlock(name="first")
        second = first.copy(
            name="second",
            placement=Placement(x=60),
        )
        assembly_value = (
            (first + second)
            .with_exploded_view(
                "Service",
                moves=[(second, (0, 25, 5))],
            )
            .show_exploded("Service")
            .with_drawing(
                second,
                name="Second",
                views={"iso": DrawingView(at=(210, 120), visual_style="shaded")},
            )
        )

        model = normalize_assembly(assembly_value)
        self.assertEqual(len(model.drawings), 1)
        self.assertIsInstance(model.drawings[0], ComponentDrawingIR)
        self.assertEqual(model.drawings[0].target, "occurrence_2")
        self.assertEqual(model.drawings[0].views[0][0], "iso")

        self.assertEqual(len(model.exploded_views), 1)
        self.assertIsInstance(model.exploded_views[0], ExplodedViewIR)
        self.assertEqual(
            model.exploded_views[0].moves[0].occurrence,
            "occurrence_2",
        )
        self.assertEqual(
            model.exploded_views[0].moves[0].translation,
            (0.0, 25.0, 5.0),
        )
        self.assertTrue(model.exploded_display_set)
        self.assertEqual(model.exploded_display, "Service")
        self.assertNotIn("$", repr(model))

        encoded = dumps_semantic_design(model)
        self.assertEqual(loads_semantic_design(encoded), model)

    def test_attachment_relationships_are_backend_neutral(self):
        parent = IRBlock(name="parent")
        rigid = IRBlock(name="rigid").attach(
            parent,
            parent=Anchor.RIGHT,
            child=Anchor.LEFT,
            gap=4,
        )
        relationship = normalize_assembly(parent + rigid).relationships[0]
        self.assertEqual(relationship.kind, "rigid")
        self.assertEqual(relationship.parent, "occurrence_1")
        self.assertEqual(relationship.child, "occurrence_2")
        self.assertEqual(relationship.parent_anchor.value, "right")
        self.assertEqual(relationship.child_anchor.value, "left")
        self.assertEqual(relationship.gap, 4)

        moving = IRBlock(name="moving").attach(
            parent,
            parent="mount",
            child="mount",
            kind="revolute",
            value=45,
            limits=(0, 120),
            flip=True,
            name="Hinge",
        )
        revolute = normalize_assembly(parent + moving).relationships[0]
        self.assertEqual(revolute.kind, "revolute")
        self.assertEqual(revolute.value, 45.0)
        self.assertEqual(revolute.limits, (0.0, 120.0))
        self.assertEqual(revolute.parent_anchor.kind, "named")
        self.assertEqual(revolute.parent_anchor.value, "mount")
        self.assertNotIn("$", repr(revolute))

        planar = IRBlock(name="planar").attach(
            parent,
            parent=Anchor.TOP,
            child=Anchor.BOTTOM,
            offset=(3, 5),
        )
        planar_ir = normalize_assembly(parent + planar).relationships[0]
        self.assertEqual(planar_ir.kind, "planar")
        self.assertEqual(planar_ir.offset, (3, 5))

        as_built = IRBlock(
            name="as_built",
            placement=Placement(x=80),
        ).attach(parent, as_built=True)
        as_built_ir = normalize_assembly(parent + as_built).relationships[0]
        self.assertTrue(as_built_ir.as_built)
        self.assertEqual(as_built_ir.kind, "rigid")
        self.assertIsNone(as_built_ir.parent_anchor)
        self.assertIsNone(as_built_ir.child_anchor)

    def test_assembly_ir_rejects_missing_relationship_target(self):
        seed = normalize_assembly(IRBlock())
        definition = seed.definitions[0]
        occurrence = OccurrenceIR(
            id="occurrence_1",
            definition=definition.id,
            placement=OccurrencePlacementIR((0, 0, 0)),
        )
        with self.assertRaises(ValueError):
            AssemblyIR(
                definitions=(definition,),
                occurrences=(occurrence,),
                relationships=(
                    RelationshipIR(
                        child="occurrence_1",
                        parent="occurrence_2",
                        kind="rigid",
                        parent_anchor=None,
                        child_anchor=None,
                        as_built=True,
                    ),
                ),
            )


if __name__ == "__main__":
    unittest.main()
