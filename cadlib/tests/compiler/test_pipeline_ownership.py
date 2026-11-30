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

    def test_runner_has_no_assembly_compatibility_dispatch(self):
        owners = _call_owners(
            _SOURCE / "runner.py",
            "_compile_assembly_with_dependencies",
        )
        self.assertEqual(owners, set())

    def test_active_assembly_facade_contains_no_legacy_command_implementation(self):
        path = _SOURCE / "assembly.py"
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
        names = {
            node.name
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
        }
        forbidden = {
            "_identity_placement",
            "_ordinary_replay_order",
            "_relationship_replay_order",
            "_occurrence_labels",
            "_occurrence_replay_variables",
            "_validate_attachment_relationships",
        }
        self.assertTrue(forbidden.isdisjoint(names))
        self.assertNotIn("drawing.create", source)
        self.assertNotIn("drawing.view.standard", source)
        self.assertNotIn("_compile_model_commands", source)

    def test_presentation_lowering_is_owned_by_semantic_solidcraft_backend(self):
        path = _SOURCE / "backends" / "solidcraft" / "assembly.py"
        source = path.read_text(encoding="utf-8")
        self.assertIn("_presentation_commands", source)
        self.assertIn("drawing.create", source)
        self.assertIn("drawing.view.standard", source)
        self.assertIn("explode.create", source)

    def test_active_source_has_no_legacy_shape_ir_type(self):
        offenders = []
        for path in _SOURCE.rglob("*.py"):
            if "LegacyShapeIR" in path.read_text(encoding="utf-8"):
                offenders.append(path.relative_to(_SOURCE).as_posix())
        self.assertEqual(offenders, [])

    def test_legacy_shape_compiler_stack_is_retired(self):
        retired = (
            "compiler/legacy.py",
            "compiler/legacy_features",
            "csg.py",
            "sketches.py",
            "features.py",
            "placement.py",
        )
        for relative in retired:
            with self.subTest(path=relative):
                self.assertFalse((_SOURCE / relative).exists())

    def test_active_frontend_and_normalizers_have_one_shape_representation(self):
        roots = (
            _SOURCE / "frontend",
            _SOURCE / "ir" / "normalizers",
        )
        offenders = []
        for root in roots:
            for path in root.rglob("*.py"):
                source = path.read_text(encoding="utf-8")
                for token in ("TypedShape", "_legacy_shape_kind"):
                    if token in source:
                        offenders.append(
                            f"{path.relative_to(_SOURCE).as_posix()}: {token}"
                        )
                tree = ast.parse(source, filename=str(path))
                for node in ast.walk(tree):
                    if (
                        isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Name)
                        and node.func.id == "Shape"
                    ):
                        offenders.append(
                            f"{path.relative_to(_SOURCE).as_posix()}: raw Shape()"
                        )
        self.assertEqual(offenders, [])

    def test_legacy_assembly_compiler_owner_is_retired(self):
        self.assertFalse(
            (_SOURCE / "compiler" / "legacy_assembly.py").exists()
        )
        assembly_source = (_SOURCE / "assembly.py").read_text(
            encoding="utf-8"
        )
        runner_source = (_SOURCE / "runner.py").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("_compile_assembly_legacy", assembly_source)
        self.assertNotIn("legacy_assembly", assembly_source)
        self.assertNotIn("legacy_assembly", runner_source)


if __name__ == "__main__":
    unittest.main()
