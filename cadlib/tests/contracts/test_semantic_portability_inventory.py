"""Inventory the normal model catalog for semantic portability."""
from pathlib import Path
import unittest

from scpf.ir import is_portable, normalize_design
from scpf.source_loader import _evaluate_script


class SemanticPortabilityInventoryTests(unittest.TestCase):
    def test_all_current_model_sources_are_semantically_portable(self):
        repo = Path(__file__).resolve().parents[3]
        sources = sorted((repo / "models").glob("*/scpf/model.py"))
        self.assertTrue(sources, "physical SCPF model catalog must not be empty")

        nonportable = []
        for source in sources:
            evaluated = _evaluate_script(source)
            design = normalize_design(evaluated.result)
            if not is_portable(design):
                nonportable.append(source.parents[1].name)

        self.assertEqual(
            nonportable,
            [],
            "physical model catalog must stay on the semantic pipeline",
        )


if __name__ == "__main__":
    unittest.main()
