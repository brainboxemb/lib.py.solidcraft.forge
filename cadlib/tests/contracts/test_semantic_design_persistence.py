"""Persisted semantic-design contract tests.

These tests do not execute authoring Python. They load the exact compiler input
that a backend may receive and require canonical round-trip stability.
"""
import unittest

from scpf.assembly_ir import AssemblyIR
from scpf.ir import (
    ConfiguredDesignIR,
    dumps_semantic_design,
)

from ._support import fixture_text, persisted_design


class PersistedSemanticDesignContractTests(unittest.TestCase):
    def test_assembly_fixture_is_canonical_and_authoring_independent(self):
        design = persisted_design("assembly_pair")

        self.assertIsInstance(design, AssemblyIR)
        self.assertEqual(len(design.definitions), 1)
        self.assertEqual(len(design.occurrences), 2)
        self.assertEqual(
            dumps_semantic_design(design),
            fixture_text("assembly_pair", "design.ir.json"),
        )

    def test_configured_assembly_fixture_is_canonical_and_authoring_independent(self):
        design = persisted_design("configured_assembly")

        self.assertIsInstance(design, ConfiguredDesignIR)
        self.assertIsInstance(design.design, AssemblyIR)
        self.assertEqual(design.configuration.active, "Normal")
        self.assertEqual(
            dumps_semantic_design(design),
            fixture_text("configured_assembly", "design.ir.json"),
        )


if __name__ == "__main__":
    unittest.main()
