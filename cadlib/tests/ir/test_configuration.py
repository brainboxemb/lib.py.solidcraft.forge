"""OO configuration authoring -> semantic IR contracts."""
import unittest

from scpf import Box, Cylinder, Parameter, feature
from scpf.ir import (
    BooleanIR,
    ConfigurationIR,
    FeatureRefIR,
    NamedFeatureIR,
    ParameterColumnIR,
    ParameterDriveIR,
    SuppressionColumnIR,
    normalize_model,
)


class ConfigurationAuthoringIRTests(unittest.TestCase):
    def test_named_feature_identity_is_semantic(self):
        body = Box(30, 30, 10)
        cutter = Cylinder(d=6, h=12)
        with feature("service_bore", suppressed=True):
            body = body - cutter

        model = normalize_model(body)
        self.assertEqual(len(model.named_features), 1)
        named = model.named_features[0]
        self.assertIsInstance(named, NamedFeatureIR)
        self.assertEqual(named.name, "service_bore")
        self.assertTrue(named.suppressed)
        self.assertEqual(named.feature, FeatureRefIR(path=("root",)))

    def test_suppression_configuration_references_semantic_history(self):
        base = Box(30, 30, 10)
        cutter = Cylinder(d=6, h=12)
        design = base - cutter
        configured = design.configure(
            active="Cut",
            columns=(cutter,),
            rows={"Cut": (False,), "Solid": (True,)},
        )

        model = normalize_model(configured)
        self.assertIsInstance(model.root, BooleanIR)
        self.assertIsInstance(model.configuration, ConfigurationIR)
        column = model.configuration.columns[0]
        self.assertIsInstance(column, SuppressionColumnIR)
        self.assertEqual(column.feature, FeatureRefIR(path=("root", "tool")))
        rendered = repr(model.configuration).lower()
        for backend_word in ("uid", "command", "replay"):
            self.assertNotIn(backend_word, rendered)


    def test_parameter_drive_is_semantic_configuration_state(self):
        width = Parameter("width", 20)
        design = Box(width, 10, 5)
        design.configure(
            active="Normal",
            columns=(width,),
            rows={"Normal": ("20 mm",), "Wide": ("30 mm",)},
            drives={"Installed": (width, "25 mm")},
        )

        model = normalize_model(design)
        self.assertIsInstance(model.configuration.columns[0], ParameterColumnIR)
        self.assertEqual(
            model.configuration.drives,
            (ParameterDriveIR("Installed", "width", "25 mm"),),
        )


if __name__ == "__main__":
    unittest.main()
