"""Guard the semantic-IR test layer against backend/compiler coupling."""
import ast
import unittest
from pathlib import Path


class IRTestOwnershipTests(unittest.TestCase):
    def test_ir_tests_do_not_import_backend_or_compatibility_lowering(self):
        root = Path(__file__).resolve().parent
        forbidden_modules = {
            "scpf.assembly",
            "scpf.backends",
            "scpf.compiler",
            "scpf.headless",
            "scpf.replay",
        }
        violations = []
        for path in sorted(root.glob("test_*.py")):
            if path == Path(__file__).resolve():
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module or ""]
                else:
                    continue
                for name in names:
                    if any(
                        name == forbidden
                        or name.startswith(forbidden + ".")
                        for forbidden in forbidden_modules
                    ):
                        violations.append(f"{path.name}: {name}")
        self.assertEqual(violations, [])


if __name__ == "__main__":
    unittest.main()
