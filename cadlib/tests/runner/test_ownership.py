"""Ownership contracts for reusable factories and script execution."""
import ast
import inspect
import unittest

import scpf
import scpf.runner as runner
import scpf.source_loader as source_loader
from scpf.frontend import model_factories


class RunnerOwnershipTests(unittest.TestCase):
    def test_public_model_factories_have_frontend_owner(self):
        self.assertIs(scpf.component, model_factories.component)
        self.assertIs(scpf.assembly, model_factories.assembly)
        self.assertIs(runner.component, model_factories.component)
        self.assertIs(runner.assembly, model_factories.assembly)
        self.assertEqual(
            model_factories.component.__module__,
            "scpf.frontend.model_factories",
        )
        self.assertEqual(
            model_factories.assembly.__module__,
            "scpf.frontend.model_factories",
        )

    def test_runner_is_orchestration_facade_not_factory_or_loader_owner(self):
        tree = ast.parse(inspect.getsource(runner))
        names = {
            node.name
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.ClassDef))
        }
        self.assertEqual(
            names,
            {
                "ModelParameterWarning",
                "_warn_missing_model_parameters",
                "_compile_assembly_result",
                "run_script",
            },
        )

    def test_factory_reflection_has_one_frontend_owner(self):
        for name in (
            "_plain_model_data",
            "_parameterized_instance",
            "_component_feature_exports",
            "_reusable_model_object",
            "_model_factory",
            "component",
            "_reusable_assembly_object",
            "_assembly_factory",
            "assembly",
        ):
            with self.subTest(name=name):
                implementation = getattr(model_factories, name)
                self.assertEqual(
                    implementation.__module__,
                    "scpf.frontend.model_factories",
                )
                self.assertFalse(hasattr(runner, name) and name.startswith("_"))

    def test_source_loading_has_no_backend_or_compiler_ownership(self):
        source = inspect.getsource(source_loader)
        self.assertNotIn("get_backend", source)
        self.assertNotIn("normalize_design", source)
        self.assertNotIn("compile_design", source)
        self.assertEqual(
            source_loader._prepare_model_source.__module__,
            "scpf.source_loader",
        )
        self.assertEqual(
            source_loader._model_import_context.__module__,
            "scpf.source_loader",
        )


if __name__ == "__main__":
    unittest.main()
