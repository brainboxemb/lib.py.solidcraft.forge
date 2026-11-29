"""Ownership contracts for reusable-model frontend authoring objects."""

import ast
import inspect
import unittest

import scpf
import scpf.model_objects as facade
from scpf.frontend import drawings, model_assembly, model_components, model_factories


class ModelObjectOwnershipTests(unittest.TestCase):
    def test_compatibility_facade_defines_no_authoring_implementation(self):
        tree = ast.parse(inspect.getsource(facade))
        owned = [
            node
            for node in tree.body
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        self.assertEqual(owned, [])

    def test_component_occurrence_objects_have_one_frontend_owner(self):
        expected = {
            facade.ModelDefinition: model_components.ModelDefinition,
            facade.Attachment: model_components.Attachment,
            facade.Placement: model_components.Placement,
            facade.ModelInstance: model_components.ModelInstance,
        }
        for exposed, owner in expected.items():
            with self.subTest(name=exposed.__name__):
                self.assertIs(exposed, owner)
                self.assertEqual(
                    exposed.__module__,
                    "scpf.frontend.model_components",
                )

    def test_drawing_objects_have_one_frontend_owner(self):
        expected = {
            facade.DrawingView: drawings.DrawingView,
            facade.DrawingNote: drawings.DrawingNote,
            facade.DrawingRevision: drawings.DrawingRevision,
            facade.DrawingDimension: drawings.DrawingDimension,
            facade.ComponentDrawing: drawings.ComponentDrawing,
        }
        for exposed, owner in expected.items():
            with self.subTest(name=exposed.__name__):
                self.assertIs(exposed, owner)
                self.assertEqual(exposed.__module__, "scpf.frontend.drawings")

    def test_assembly_objects_have_one_frontend_owner(self):
        expected = {
            facade.AssemblyAnchor: model_assembly.AssemblyAnchor,
            facade.ExplodedView: model_assembly.ExplodedView,
            facade.Assembly: model_assembly.Assembly,
        }
        for exposed, owner in expected.items():
            with self.subTest(name=exposed.__name__):
                self.assertIs(exposed, owner)
                self.assertEqual(
                    exposed.__module__,
                    "scpf.frontend.model_assembly",
                )

    def test_reusable_model_decorators_have_frontend_owner(self):
        self.assertIs(scpf.component, model_factories.component)
        self.assertIs(scpf.assembly, model_factories.assembly)
        self.assertEqual(
            scpf.component.__module__,
            "scpf.frontend.model_factories",
        )
        self.assertEqual(
            scpf.assembly.__module__,
            "scpf.frontend.model_factories",
        )

    def test_public_scpf_imports_keep_existing_class_identity(self):
        self.assertIs(scpf.Placement, facade.Placement)
        self.assertIs(scpf.DrawingView, facade.DrawingView)
        self.assertIs(scpf.DrawingNote, facade.DrawingNote)
        self.assertIs(scpf.DrawingRevision, facade.DrawingRevision)
        self.assertIs(scpf.DrawingDimension, facade.DrawingDimension)


if __name__ == "__main__":
    unittest.main()
