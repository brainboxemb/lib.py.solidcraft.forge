"""Versioned semantic-design persistence across compiler root families."""

import json
import unittest

from scpf.assembly_ir import (
    AnchorReferenceIR,
    AssemblyIR,
    ComponentDefinitionIR,
    OccurrenceIR,
    OccurrencePlacementIR,
    RelationshipIR,
)
from scpf.frontend.scalars import Parameter
from scpf.ir import (
    BoxIR,
    ConfigurationIR,
    ConfigurationRowIR,
    ConfiguredDesignIR,
    FeatureRefIR,
    ModelIR,
    ParameterCellIR,
    ParameterColumnIR,
    ParameterDriveIR,
    ParameterIR,
    PlacementIR,
    SEMANTIC_DESIGN_FORMAT,
    SEMANTIC_DESIGN_VERSION,
    PlaneIR,
    RectangleProfileIR,
    SheetBaseIR,
    SheetHemIR,
    SheetPerforateIR,
    SheetRuleIR,
    SketchIR,
    dumps_model_ir,
    dumps_semantic_design,
    loads_model_ir,
    loads_semantic_design,
)


def component_model(width):
    parameter = Parameter("width", width)
    return ModelIR(
        root=PlacementIR(
            primitive=BoxIR(parameter, 10, 5),
            point=(0, 0, 0),
            anchor=(0, 0, 0),
        ),
        parameters=(ParameterIR("width", width),),
    )


def assembly_design():
    spacing = Parameter("spacing", 50)
    first = ComponentDefinitionIR(
        id="definition_1",
        class_name="LeftBlock",
        model=component_model(20),
        parameters=(("width", 20),),
        fixed_inputs=(),
        external_parameters=(),
        input_bindings=(),
        anchors=(),
        exported_features=("body",),
        exported_feature_refs=(("body", FeatureRefIR(path=("root",))),),
    )
    second = ComponentDefinitionIR(
        id="definition_2",
        class_name="RightBlock",
        model=component_model(30),
        parameters=(("width", 30),),
        fixed_inputs=(),
        external_parameters=(),
        input_bindings=(),
        anchors=(),
        exported_features=(),
    )
    return AssemblyIR(
        definitions=(first, second),
        occurrences=(
            OccurrenceIR(
                id="occurrence_1",
                definition="definition_1",
                placement=OccurrencePlacementIR((0, 0, 0)),
                name="left",
            ),
            OccurrenceIR(
                id="occurrence_2",
                definition="definition_2",
                placement=OccurrencePlacementIR((spacing, 0, 0)),
                name="right",
            ),
        ),
        relationships=(
            RelationshipIR(
                child="occurrence_2",
                parent="occurrence_1",
                kind="rigid",
                parent_anchor=AnchorReferenceIR("standard", "right"),
                child_anchor=AnchorReferenceIR("standard", "left"),
                gap=spacing / 10,
            ),
        ),
    )


class SemanticDesignSerializationTests(unittest.TestCase):
    def assert_round_trip(self, design):
        rendered = dumps_semantic_design(design)
        document = __import__("json").loads(rendered)
        self.assertEqual(document["format"], SEMANTIC_DESIGN_FORMAT)
        self.assertEqual(document["version"], SEMANTIC_DESIGN_VERSION)
        restored = loads_semantic_design(rendered)
        self.assertEqual(restored, design)
        self.assertEqual(dumps_semantic_design(restored), rendered)
        return restored

    def test_model_ir_round_trips_through_generic_design_envelope(self):
        model = component_model(22)
        restored = self.assert_round_trip(model)
        self.assertIsInstance(restored, ModelIR)
        self.assertEqual(restored.parameters, (ParameterIR("width", 22),))

    def test_assembly_ir_keeps_component_and_design_parameter_scopes(self):
        restored = self.assert_round_trip(assembly_design())

        self.assertIsInstance(restored, AssemblyIR)
        self.assertEqual(
            [
                definition.model.parameters[0].value
                for definition in restored.definitions
            ],
            [20, 30],
        )
        self.assertEqual(
            [
                definition.model.root.primitive.length.value
                for definition in restored.definitions
            ],
            [20, 30],
        )

        spacing = restored.occurrences[1].placement.position[0]
        self.assertIsInstance(spacing, Parameter)
        self.assertEqual((spacing.name, spacing.value), ("spacing", 50))

        gap = restored.relationships[0].gap
        self.assertEqual(gap.value, 5)
        self.assertEqual(
            tuple(parameter.name for parameter in gap.parameters),
            ("spacing",),
        )

    def test_v1_assembly_without_presentation_field_remains_loadable(self):
        rendered = dumps_semantic_design(assembly_design())
        document = json.loads(rendered)
        self.assertIn("presentation", document["design"]["fields"])
        document["design"]["fields"].pop("presentation")

        restored = loads_semantic_design(
            json.dumps(document, sort_keys=True)
        )
        self.assertIsInstance(restored, AssemblyIR)
        self.assertIsNone(restored.presentation)
        self.assertEqual(restored.definitions, assembly_design().definitions)

    def test_configured_assembly_round_trips_as_one_semantic_design(self):
        configured = ConfiguredDesignIR(
            design=assembly_design(),
            configuration=ConfigurationIR(
                active="Normal",
                columns=(ParameterColumnIR("spacing"),),
                rows=(
                    ConfigurationRowIR(
                        "Normal",
                        (ParameterCellIR("50"),),
                    ),
                    ConfigurationRowIR(
                        "Wide",
                        (ParameterCellIR("70"),),
                    ),
                ),
            ),
        )

        restored = self.assert_round_trip(configured)
        self.assertIsInstance(restored, ConfiguredDesignIR)
        self.assertIsInstance(restored.design, AssemblyIR)
        self.assertEqual(restored.configuration.active, "Normal")

    def test_configuration_drives_round_trip_without_changing_empty_v1_tables(self):
        configured = ConfiguredDesignIR(
            design=assembly_design(),
            configuration=ConfigurationIR(
                active="Normal",
                columns=(ParameterColumnIR("spacing"),),
                rows=(
                    ConfigurationRowIR("Normal", (ParameterCellIR("50"),)),
                    ConfigurationRowIR("Wide", (ParameterCellIR("70"),)),
                ),
                drives=(
                    ParameterDriveIR("Installed", "spacing", "65 mm"),
                ),
            ),
        )
        restored = self.assert_round_trip(configured)
        self.assertEqual(
            restored.configuration.drives,
            (ParameterDriveIR("Installed", "spacing", "65 mm"),),
        )

    def test_valid_sheet_history_round_trips_with_sheet_base_identity(self):
        base = SheetBaseIR(
            blank=SketchIR(
                name="Blank",
                plane=PlaneIR("XY"),
                profiles=(RectangleProfileIR(80, 40),),
            ),
            rule=SheetRuleIR("Rule", 2, 2, 0.5),
        )
        model = ModelIR(
            root=SheetPerforateIR(
                base=SheetHemIR(
                    base=base,
                    edges=((40, 0, 2),),
                    length=8,
                ),
                diameter=4,
                pitch=8,
            ),
            parameters=(),
        )
        restored = self.assert_round_trip(model)
        self.assertIsInstance(restored.root, SheetPerforateIR)
        self.assertIsInstance(restored.root.base, SheetHemIR)
        self.assertIsInstance(restored.root.base.base, SheetBaseIR)

    def test_legacy_model_api_remains_model_only(self):
        model = component_model(18)
        legacy = dumps_model_ir(model)
        self.assertEqual(loads_model_ir(legacy), model)

        with self.assertRaises(TypeError):
            dumps_model_ir(assembly_design())

    def test_generic_loader_rejects_legacy_model_envelope(self):
        with self.assertRaisesRegex(ValueError, "semantic design document"):
            loads_semantic_design(dumps_model_ir(component_model(18)))


if __name__ == "__main__":
    unittest.main()
