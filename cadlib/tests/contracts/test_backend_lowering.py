"""Persisted semantic IR -> backend document contract tests.

These tests never execute the Python authoring fixtures. The deserialized IR is
the sole input to each backend, so a failure here belongs to backend lowering
rather than frontend normalization.
"""
import unittest

from scpf.backends.mitcad import compile_ir as compile_mitcad_ir
from scpf.backends.solidcraft import compile_ir as compile_solidcraft_ir
from scpf.compiler import ModelError
from scpf.ir import dumps_model_ir

from ._support import fixture_json, persisted_model


class BackendLoweringContractTests(unittest.TestCase):
    def test_same_persisted_ir_drives_solidcraft_and_mitcad(self):
        for fixture, model_name in (
            ("simple_box", "SimpleBox"),
            ("circle_negative_extrude", "NegativeCircleExtrude"),
        ):
            with self.subTest(fixture=fixture, backend="solidcraft"):
                model = persisted_model(fixture)
                before = dumps_model_ir(model)
                first = compile_solidcraft_ir(model, model_name)
                second = compile_solidcraft_ir(model, model_name)
                self.assertEqual(
                    first,
                    fixture_json(fixture, "model.solidcraft.json"),
                )
                self.assertEqual(second, first)
                self.assertEqual(dumps_model_ir(model), before)

            with self.subTest(fixture=fixture, backend="mitcad"):
                model = persisted_model(fixture)
                before = dumps_model_ir(model)
                first = compile_mitcad_ir(model, model_name)
                second = compile_mitcad_ir(model, model_name)
                self.assertEqual(
                    first,
                    fixture_json(fixture, "model.mitcad.json"),
                )
                self.assertEqual(second, first)
                self.assertEqual(dumps_model_ir(model), before)

    def test_configured_named_feature_lowers_from_ir_and_mitcad_fails_closed(self):
        model = persisted_model("configured_boolean")
        document = compile_solidcraft_ir(model, "ConfiguredBoolean")
        commands = document["commands"]

        self.assertTrue(any(
            row["command"] == "timeline.suppress"
            for row in commands
        ))
        rows = [
            row["params"]
            for row in commands
            if row["command"] == "config.row"
        ]
        self.assertEqual(
            [
                (
                    row.get("name"),
                    row.get("rename"),
                    row.get("values"),
                )
                for row in rows
            ],
            [
                ("Default", "Free", None),
                (
                    "Free",
                    None,
                    {"suppress:$config_name_1": "true"},
                ),
                (
                    "Installed",
                    None,
                    {"suppress:$config_name_1": "false"},
                ),
            ],
        )

        with self.assertRaisesRegex(
            ModelError,
            "initially suppressed named features",
        ):
            compile_mitcad_ir(model, "ConfiguredBoolean")


if __name__ == "__main__":
    unittest.main()
