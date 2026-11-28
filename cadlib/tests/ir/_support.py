"""Pure helpers for the OO-authoring -> semantic-IR test boundary.

Importing this module must not import a backend, replay transport or legacy
compiler compatibility path.
"""
import unittest

from scpf.ir import LegacyShapeIR, normalize_model, normalize_shape


class SemanticIRTestCase(unittest.TestCase):
    def assert_typed_ir(self, shape):
        """Normalize one authored Shape and require typed semantic IR."""
        model = normalize_shape(shape)
        self.assertNotIsInstance(model.root, LegacyShapeIR)
        return model

    def assert_typed_model_ir(self, model):
        """Normalize one authored final model and require typed semantic IR."""
        normalized = normalize_model(model)
        self.assertNotIsInstance(normalized.root, LegacyShapeIR)
        return normalized


__all__ = [
    "LegacyShapeIR",
    "SemanticIRTestCase",
    "normalize_model",
    "normalize_shape",
]
