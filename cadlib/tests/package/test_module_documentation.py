"""Static contracts for Python module ownership documentation."""

import ast
from pathlib import Path
import unittest


class ModuleDocumentationTests(unittest.TestCase):
    """Keep implementation-owner headers useful without prescribing prose."""

    def test_owner_modules_document_boundaries_and_lifecycle(self):
        package_root = Path(__file__).resolve().parents[2] / "src" / "scpf"
        owner_roots = ("frontend", "ir", "backends", "compiler")
        top_level_owners = (
            "__main__.py",
            "assembly.py",
            "assembly_ir.py",
            "bounds.py",
            "cadmath.py",
            "configurations.py",
            "core.py",
            "csg.py",
            "explicit_sketch.py",
            "features.py",
            "headless.py",
            "live.py",
            "model_metadata.py",
            "model_objects.py",
            "placement.py",
            "replay.py",
            "runner.py",
            "scalar_ir.py",
            "sketches.py",
            "source_loader.py",
            "version.py",
            "agent/knowledge.py",
        )

        paths = []
        for owner_root in owner_roots:
            paths.extend((package_root / owner_root).rglob("*.py"))
        paths.extend(package_root / path for path in top_level_owners)

        violations = []
        for path in sorted(set(paths)):
            relative = path.relative_to(package_root)
            if path.name == "__init__.py":
                continue

            tree = ast.parse(
                path.read_text(encoding="utf-8"),
                filename=str(path),
            )
            docstring = ast.get_docstring(tree, clean=False)
            if not docstring:
                violations.append(f"{relative}: missing module docstring")
                continue

            missing = [
                marker
                for marker in ("Inputs:", "Outputs:", "Lifecycle:")
                if marker not in docstring
            ]
            if missing:
                violations.append(
                    f"{relative}: missing {', '.join(missing)}"
                )

        self.assertEqual(violations, [])


    def test_active_modules_keep_public_definitions_before_private_implementation(self):
        """Keep active owners readable from contract to implementation."""

        package_root = Path(__file__).resolve().parents[2] / "src" / "scpf"
        paths = [
            path
            for path in (package_root / "frontend").glob("*.py")
            if path.name != "__init__.py"
        ]
        paths.extend(
            package_root / relative
            for relative in (
                "__main__.py",
                "agent/knowledge.py",
                "model_metadata.py",
                "runner.py",
                "replay.py",
                "headless.py",
                "live.py",
                "cadmath.py",
                "scalar_ir.py",
                "ir/features.py",
                "ir/presentation.py",
                "ir/normalizers/configuration.py",
                "ir/normalizers/sketch.py",
                "backends/solidcraft/dispatch.py",
                "assembly.py",
                "assembly_ir.py",
                "ir/serialization.py",
                "backends/solidcraft/assembly.py",
            )
        )
        definition_time_exceptions = {
            "frontend/model_components.py": {"_next_occurrence_id"},
            "frontend/selectors.py": {"_BoundOffset", "_AxisRef"},
        }

        violations = []
        for path in sorted(paths):
            relative = path.relative_to(package_root).as_posix()
            tree = ast.parse(
                path.read_text(encoding="utf-8"),
                filename=str(path),
            )
            exceptions = definition_time_exceptions.get(relative, set())
            private_seen = None

            for node in tree.body:
                if not isinstance(
                    node,
                    (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
                ):
                    continue

                name = node.name
                if name in exceptions:
                    continue

                is_private = name.startswith("_")
                if is_private and private_seen is None:
                    private_seen = name
                    continue

                if not is_private and private_seen is not None:
                    violations.append(
                        f"{relative}: public {name} follows private "
                        f"{private_seen}"
                    )

        self.assertEqual(violations, [])


if __name__ == "__main__":
    unittest.main()
