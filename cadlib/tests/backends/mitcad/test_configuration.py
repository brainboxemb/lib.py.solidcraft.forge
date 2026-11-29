"""Mitcad configuration lowering starts at semantic IR."""
import unittest

from scpf.backends.mitcad import compile_ir
from scpf.compiler import ModelError
from scpf.ir import (
    BooleanIR,
    BoxIR,
    ConfigurationIR,
    ConfigurationRowIR,
    CylinderIR,
    FeatureRefIR,
    ModelIR,
    ParameterCellIR,
    ParameterColumnIR,
    PlacementIR,
    SphereIR,
    SuppressionColumnIR,
)


def placement(primitive, point=(0, 0, 0), anchor=(0, 0, 0)):
    return PlacementIR(
        primitive=primitive,
        point=point,
        anchor=anchor,
        explicit=point != (0, 0, 0),
    )


def configured_boolean(feature_path):
    sphere = placement(SphereIR(radius=10))
    extension = placement(BoxIR(30, 30, 20), point=(18, 0, 10))
    joined = BooleanIR("join", sphere, extension)
    bore = placement(CylinderIR(60, 8, "X"))
    cut = BooleanIR("cut", joined, bore)
    clip = placement(BoxIR(50, 50, 30), point=(0, 0, 15))
    root = BooleanIR("intersect", cut, clip)
    return ModelIR(
        root=root,
        parameters=(),
        configuration=ConfigurationIR(
            active="Active",
            columns=(
                SuppressionColumnIR(FeatureRefIR(feature_path)),
            ),
            rows=(
                ConfigurationRowIR("Active", (False,)),
                ConfigurationRowIR("Suppressed", (True,)),
            ),
        ),
    )


class MitcadConfigurationLoweringTests(unittest.TestCase):
    def test_boolean_configuration_binds_root_feature_result(self):
        document = compile_ir(
            configured_boolean(("root",)),
            "PrimitiveCsgConfigured",
        )
        features = [
            row
            for row in document["commands"]
            if row.get("cmd") == "add_feature"
        ]
        self.assertEqual(
            [row["def"]["operation"] for row in features],
            ["new_body", "join", "cut", "intersect"],
        )
        bound = [
            row for row in features
            if row.get("as") == "configured_feature"
        ]
        self.assertEqual(len(bound), 1)
        self.assertEqual(bound[0]["def"]["operation"], "intersect")

        suppression = next(
            row for row in document["commands"]
            if row.get("cmd") == "suppress_feature"
        )
        self.assertEqual(
            suppression["uid"],
            {"ref": "configured_feature.uid"},
        )
        self.assertEqual(
            document["commands"][-1],
            {"cmd": "apply_configuration", "name": "Active"},
        )

    def test_boolean_configuration_binds_nested_tool_feature(self):
        document = compile_ir(
            configured_boolean(("root", "target", "tool")),
            "PrimitiveCsgBoreConfigured",
        )
        features = [
            row
            for row in document["commands"]
            if row.get("cmd") == "add_feature"
        ]
        bound = [
            row for row in features
            if row.get("as") == "configured_feature"
        ]
        self.assertEqual(len(bound), 1)
        self.assertEqual(bound[0]["def"]["type"], "cylinder")
        self.assertEqual(bound[0]["def"]["operation"], "cut")

    def test_parameter_table_fails_closed_at_backend_boundary(self):
        model = ModelIR(
            root=placement(BoxIR(40, 30, 10)),
            parameters=(),
            configuration=ConfigurationIR(
                active="Default",
                columns=(ParameterColumnIR("width"),),
                rows=(
                    ConfigurationRowIR(
                        "Default",
                        (ParameterCellIR("40 mm"),),
                    ),
                ),
            ),
        )
        with self.assertRaisesRegex(
            ModelError,
            "does not support Forge configurations outside",
        ):
            compile_ir(model, "UnsupportedTable")


if __name__ == "__main__":
    unittest.main()
