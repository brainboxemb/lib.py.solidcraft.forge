"""Enforce the persisted-IR -> backend unit-test ownership boundary."""
import ast
import unittest
from pathlib import Path


class BackendImplementationOwnershipTests(unittest.TestCase):
    def test_backend_entrypoints_are_owned_by_small_dispatch_modules(self):
        from scpf.backends import get_backend

        self.assertEqual(
            get_backend("solidcraft").compile_ir.__module__,
            "scpf.backends.solidcraft.dispatch",
        )
        self.assertEqual(
            get_backend("mitcad").compile_ir.__module__,
            "scpf.backends.mitcad.dispatch",
        )

    def test_representative_helpers_have_domain_owners(self):
        from scpf.backends.solidcraft import (
            _box_command,
            _solidcraft_profile_commands,
            _hole_commands,
            _chamfer_commands,
            _sheet_base_commands,
            _portable_configuration_commands,
        )
        from scpf.backends.mitcad import (
            _box_command as _mitcad_box_command,
            _mitcad_sketch_plane,
            _extrude_commands as _mitcad_extrude_commands,
            _mitcad_configuration_commands,
        )

        expected = {
            _box_command: "scpf.backends.solidcraft.primitives",
            _solidcraft_profile_commands: "scpf.backends.solidcraft.sketch",
            _hole_commands: "scpf.backends.solidcraft.features",
            _chamfer_commands: "scpf.backends.solidcraft.operations",
            _sheet_base_commands: "scpf.backends.solidcraft.sheet_metal",
            _portable_configuration_commands: "scpf.backends.solidcraft.configuration",
            _mitcad_box_command: "scpf.backends.mitcad.primitives",
            _mitcad_sketch_plane: "scpf.backends.mitcad.sketch",
            _mitcad_extrude_commands: "scpf.backends.mitcad.operations",
            _mitcad_configuration_commands: "scpf.backends.mitcad.configuration",
        }
        for implementation, module in expected.items():
            with self.subTest(implementation=implementation.__name__):
                self.assertEqual(implementation.__module__, module)

    def test_active_backends_do_not_use_primitive_compatibility_geometry_helpers(self):
        source_root = Path(__file__).resolve().parents[2] / "src" / "scpf"
        forbidden = (
            "_box_corner_from_anchor",
            "_primitive_center_from_anchor",
            "_cylinder_base_from_anchor",
            "_cone_base_from_anchor",
            "_sphere_center_from_anchor",
        )
        violations = []
        for backend in ("solidcraft", "mitcad"):
            root = source_root / "backends" / backend
            for path in sorted(root.glob("*.py")):
                source = path.read_text(encoding="utf-8")
                for name in forbidden:
                    if name in source:
                        violations.append(f"{backend}/{path.name}: {name}")
        self.assertEqual(violations, [])

    def test_solidcraft_backend_has_no_legacy_compiler_dependency(self):
        root = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "scpf"
            / "backends"
            / "solidcraft"
        )
        violations = []
        forbidden_names = {
            "_compile_model_commands",
            "_compile_shape_legacy_with_dependencies",
            "compile_shape_legacy_with_dependencies",
        }
        for path in sorted(root.glob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    if any(
                        alias.name.endswith("compiler.legacy")
                        for alias in node.names
                    ):
                        violations.append(
                            f"{path.name}: imports legacy compiler module"
                        )
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    names = {alias.name for alias in node.names}
                    if module.endswith("compiler.legacy"):
                        violations.append(
                            f"{path.name}: imports legacy compiler module"
                        )
                    if module.endswith("compiler") and names & forbidden_names:
                        violations.append(
                            f"{path.name}: imports {sorted(names & forbidden_names)}"
                        )
                elif isinstance(node, ast.Name) and node.id in forbidden_names:
                    violations.append(
                        f"{path.name}: references {node.id}"
                    )

        self.assertEqual(violations, [])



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
