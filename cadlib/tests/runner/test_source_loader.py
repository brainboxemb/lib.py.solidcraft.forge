"""Trusted source loading is tested before backend compilation."""
import ast
import importlib
import sys
import tempfile
import unittest
from pathlib import Path

from scpf.source_loader import _model_import_context, _prepare_model_source


class SourceLoaderTests(unittest.TestCase):
    def test_explicit_function_root_gets_implicit_return(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.py"
            path.write_text(
                "def Plate():\n"
                "    Box(20, 10, 5)\n"
                "Plate()\n",
                encoding="utf-8",
            )
            prepared = _prepare_model_source(path)

        self.assertEqual(prepared.name, "Plate")
        self.assertIsInstance(prepared.definition, ast.FunctionDef)
        self.assertIsInstance(prepared.definition.body[-1], ast.Return)
        self.assertEqual(prepared.last.value.func.id, "Plate")

    def test_single_public_build_class_is_selected_without_launcher(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.py"
            path.write_text(
                "class Plate:\n"
                "    width = 20\n"
                "    def build(self):\n"
                "        Box(self.width, 10, 5)\n",
                encoding="utf-8",
            )
            prepared = _prepare_model_source(path)

        self.assertEqual(prepared.name, "Plate")
        self.assertEqual(tuple(prepared.model_classes), ("Plate",))
        build = next(
            member
            for member in prepared.definition.body
            if isinstance(member, ast.FunctionDef)
            and member.name == "build"
        )
        self.assertIsInstance(build.body[-1], ast.Return)
        self.assertEqual(prepared.last.value.func.id, "Plate")

    def test_ambiguous_source_requires_explicit_root(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.py"
            path.write_text(
                "class Left:\n"
                "    def build(self):\n"
                "        Box(1, 1, 1)\n"
                "class Right:\n"
                "    def build(self):\n"
                "        Box(2, 2, 2)\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(SyntaxError, "candidates: Left, Right"):
                _prepare_model_source(path)

    def test_local_import_namespace_is_isolated_per_model_root(self):
        module_name = "local_part"
        previous = sys.modules.get(module_name)
        try:
            values = []
            for value in ("left", "right"):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    path = root / "model.py"
                    path.write_text("# source root\n", encoding="utf-8")
                    (root / f"{module_name}.py").write_text(
                        f"VALUE = {value!r}\n",
                        encoding="utf-8",
                    )
                    with _model_import_context(path):
                        module = importlib.import_module(module_name)
                        values.append(module.VALUE)
                    self.assertNotIn(module_name, sys.modules)

            self.assertEqual(values, ["left", "right"])
        finally:
            sys.modules.pop(module_name, None)
            if previous is not None:
                sys.modules[module_name] = previous


if __name__ == "__main__":
    unittest.main()
