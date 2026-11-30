"""SolidCraft backend tests consume semantic IR, never authoring objects."""
import unittest

from scpf.backends.solidcraft import compile_ir

from .._support import fixture_json, persisted_model


class SolidCraftIRLoweringTests(unittest.TestCase):
    def test_persisted_primitive_and_sketch_models_lower_deterministically(self):
        for fixture, name in (
            ("simple_box", "SimpleBox"),
            ("circle_negative_extrude", "NegativeCircleExtrude"),
        ):
            with self.subTest(fixture=fixture):
                model = persisted_model(fixture)
                first = compile_ir(model, name)
                second = compile_ir(model, name)
                self.assertEqual(
                    first,
                    fixture_json(fixture, "model.solidcraft.json"),
                )
                self.assertEqual(second, first)

    def test_persisted_configuration_lowers_named_feature_commands(self):
        document = compile_ir(
            persisted_model("configured_boolean"),
            "ConfiguredBoolean",
        )
        commands = document["commands"]
        self.assertTrue(any(
            row["command"] == "timeline.suppress"
            for row in commands
        ))
        self.assertTrue(any(
            row["command"] == "config.row"
            for row in commands
        ))


if __name__ == "__main__":
    unittest.main()
