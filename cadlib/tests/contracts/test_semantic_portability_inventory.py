"""Inventory the normal model catalog for remaining LegacyShapeIR fallback."""
import json
from pathlib import Path
import unittest

from scpf.assembly_ir import AssemblyIR
from scpf.ir import (
    ConfiguredDesignIR,
    LegacyShapeIR,
    ModelIR,
    is_portable,
    normalize_design,
)
from scpf.source_loader import _evaluate_script


def _legacy_kinds(design):
    if isinstance(design, ModelIR):
        return (
            (design.root.source_kind,)
            if isinstance(design.root, LegacyShapeIR)
            else ()
        )
    if isinstance(design, AssemblyIR):
        return tuple(
            kind
            for definition in design.definitions
            for kind in _legacy_kinds(definition.model)
        )
    if isinstance(design, ConfiguredDesignIR):
        return _legacy_kinds(design.design)
    return (type(design).__name__,)


class SemanticPortabilityInventoryTests(unittest.TestCase):
    def test_all_current_model_sources_are_semantically_portable(self):
        repo = Path(__file__).resolve().parents[3]
        sources = sorted((repo / "models").glob("*/scpf/model.py"))
        self.assertTrue(sources, "physical SCPF model catalog must not be empty")

        legacy = {}
        for source in sources:
            evaluated = _evaluate_script(source)
            design = normalize_design(evaluated.result)
            if not is_portable(design):
                legacy[source.parents[1].name] = _legacy_kinds(design)

        expected = {}

        self.assertEqual(
            legacy,
            expected,
            "physical model catalog must stay free of LegacyShapeIR fallback. "
            + json.dumps(legacy, sort_keys=True),
        )


if __name__ == "__main__":
    unittest.main()
