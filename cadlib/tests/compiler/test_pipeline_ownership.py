"""Guard the one normal semantic compiler path after Block D."""
import ast
import unittest
from pathlib import Path


_SOURCE = Path(__file__).resolve().parents[2] / "src" / "scpf"


def _call_owners(path, target):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    owners = set()

    class Visitor(ast.NodeVisitor):
        def __init__(self):
            self.stack = []

        def visit_FunctionDef(self, node):
            self.stack.append(node.name)
            self.generic_visit(node)
            self.stack.pop()

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_Call(self, node):
            name = None
            if isinstance(node.func, ast.Name):
                name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                name = node.func.attr
            if name == target:
                owners.add(self.stack[-1] if self.stack else "<module>")
            self.generic_visit(node)

    Visitor().visit(tree)
    return owners


class SemanticPipelineOwnershipTests(unittest.TestCase):
    def test_compiler_shape_facade_has_no_legacy_dispatch(self):
        source = (_SOURCE / "compiler" / "dispatch.py").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("compiler.legacy", source)
        self.assertNotIn("compile_shape_legacy", source)

    def test_runner_legacy_assembly_call_is_presentation_only(self):
        owners = _call_owners(
            _SOURCE / "runner.py",
            "_compile_assembly_with_dependencies",
        )
        self.assertEqual(owners, {"_compile_assembly_result"})

    def test_assembly_legacy_lowering_is_called_only_by_compatibility_facade(self):
        owners = _call_owners(
            _SOURCE / "assembly.py",
            "_compile_assembly_legacy_with_dependencies",
        )
        self.assertEqual(owners, {"_compile_assembly_with_dependencies"})


if __name__ == "__main__":
    unittest.main()
