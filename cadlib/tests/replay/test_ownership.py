"""Guard replay tests at backend-document -> execution boundary."""
import ast
import unittest
from pathlib import Path


class ReplayTestOwnershipTests(unittest.TestCase):
    def test_replay_tests_do_not_build_input_through_frontend_or_backend_lowering(self):
        root = Path(__file__).resolve().parent
        forbidden = (
            "scpf.frontend",
            "scpf.compiler",
            "scpf.ir",
            "scpf.assembly",
            "scpf.model_objects",
            "scpf.configurations",
            "scpf.backends.solidcraft",
            "scpf.backends.mitcad",
        )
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
                    if name == "scpf":
                        violations.append(
                            f"{path.name}: public scpf authoring import"
                        )
                    elif any(
                        name == prefix or name.startswith(prefix + ".")
                        for prefix in forbidden
                    ):
                        violations.append(f"{path.name}: {name}")

        self.assertEqual(violations, [])


if __name__ == "__main__":
    unittest.main()
