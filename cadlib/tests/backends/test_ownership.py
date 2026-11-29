"""Enforce the persisted-IR -> backend unit-test ownership boundary."""
import ast
import unittest
from pathlib import Path


class BackendTestOwnershipTests(unittest.TestCase):
    def test_backend_tests_do_not_manufacture_input_through_frontend_or_compiler(self):
        root = Path(__file__).resolve().parent
        violations = []
        forbidden_modules = (
            "scpf.frontend",
            "scpf.runner",
            "scpf.model_objects",
            "scpf.configurations",
            "scpf.assembly",
        )

        for path in sorted(root.rglob("test_*.py")):
            if path == Path(__file__).resolve():
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        name = alias.name
                        if name == "scpf" or any(
                            name == prefix or name.startswith(prefix + ".")
                            for prefix in forbidden_modules
                        ):
                            violations.append(f"{path.relative_to(root)}: import {name}")
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    names = {alias.name for alias in node.names}
                    if module == "scpf":
                        violations.append(
                            f"{path.relative_to(root)}: public scpf authoring import"
                        )
                    if any(
                        module == prefix or module.startswith(prefix + ".")
                        for prefix in forbidden_modules
                    ):
                        violations.append(
                            f"{path.relative_to(root)}: from {module}"
                        )
                    if (
                        module == "scpf.compiler"
                        and names - {"ModelError"}
                    ):
                        violations.append(
                            f"{path.relative_to(root)}: compiler facade import {sorted(names)}"
                        )
                    if module.startswith("scpf.ir") and any(
                        name.startswith("normalize") for name in names
                    ):
                        violations.append(
                            f"{path.relative_to(root)}: IR normalizer import {sorted(names)}"
                        )

        self.assertEqual(violations, [])


if __name__ == "__main__":
    unittest.main()
