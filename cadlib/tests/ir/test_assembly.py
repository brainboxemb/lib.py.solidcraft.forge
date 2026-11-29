"""OO reusable-component/Assembly authoring -> semantic IR contracts."""
import unittest

from scpf import Anchor, AnchorFrame, Box, Parameter, Placement, component
from scpf.assembly_ir import (
    AnchorFrameIR,
    AssemblyIR,
    ComponentDefinitionIR,
    OccurrencePlacementIR,
    normalize_assembly,
)
from scpf.ir import BoxIR, FeatureRefIR, PlacementIR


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


if __name__ == "__main__":
    unittest.main()
