"""Compiler semantic dispatch must not recreate or normalize backend input."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from scpf.compiler.semantic import compile_semantic_design_with_dependencies


class SemanticCompilerDispatchTests(unittest.TestCase):
    def test_dispatch_passes_exact_semantic_object_to_backend(self):
        design = object()
        compile_design = Mock(return_value=({"commands": []}, frozenset()))
        adapter = SimpleNamespace(compile_design=compile_design)

        with patch("scpf.backends.get_backend", return_value=adapter) as backend:
            result = compile_semantic_design_with_dependencies(
                design,
                "PersistedDesign",
                backend="solidcraft",
            )

        backend.assert_called_once_with("solidcraft")
        compile_design.assert_called_once_with(design, "PersistedDesign")
        self.assertIs(compile_design.call_args.args[0], design)
        self.assertEqual(result, ({"commands": []}, frozenset()))


if __name__ == "__main__":
    unittest.main()
