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
    def test_all_current_model_sources_report_legacy_semantic_fallbacks(self):
        repo = Path(__file__).resolve().parents[3]
        sources = sorted((repo / "models").glob("*/scpf/model.py"))
        self.assertEqual(len(sources), 60)

        legacy = {}
        for source in sources:
            evaluated = _evaluate_script(source)
            design = normalize_design(evaluated.result)
            if not is_portable(design):
                legacy[source.parents[1].name] = _legacy_kinds(design)

        expected = {
            "anchored-holes": ("rectangular_pattern",),
            "appearance-color": ("appearance_assignment",),
            "rectangular-pattern": ("rectangular_pattern",),
            "sample-plate-drawing": ("union",),
            "sheet-fold": ("sheet_fold",),
            "xz-anchor": ("material_assignment",),
        }
        self.assertEqual(
            legacy,
            expected,
            "LegacyShapeIR inventory changed; migrate the intended family or "
            "explain any newly introduced fallback before updating this baseline. "
            + json.dumps(legacy, sort_keys=True),
        )


if __name__ == "__main__":
    unittest.main()
