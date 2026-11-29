"""Authoring -> semantic-IR contract tests.

These tests execute only the trusted Python files under `tests/fixtures` and
stop at semantic normalization. Backend lowering and CAD runtime behavior are
deliberately outside this layer.
"""
import unittest

from scpf.ir import dumps_model_ir

from ._support import authoring_model, fixture_text


class AuthoringToIRContractTests(unittest.TestCase):
    def test_python_fixtures_match_persisted_semantic_ir(self):
        for fixture in (
            "simple_box",
            "circle_negative_extrude",
            "configured_boolean",
        ):
            with self.subTest(fixture=fixture):
                _name, model = authoring_model(fixture)
                self.assertEqual(
                    dumps_model_ir(model),
                    fixture_text(fixture, "model.ir.json"),
                )


if __name__ == "__main__":
    unittest.main()
