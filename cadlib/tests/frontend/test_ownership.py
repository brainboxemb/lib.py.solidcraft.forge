"""Frontend ownership and compatibility-facade contracts."""

import ast
import inspect
import textwrap
import unittest

import scpf
import scpf.bounds as bounds
import scpf.core as core
from scpf.frontend import (
    configuration,
    features,
    history,
    modifiers,
    operations,
    patterns,
    placement,
    presentation,
    primitives,
    profiles,
    scalars,
    selectors,
    shape,
    sheet_metal,
    sketch,
)


class FrontendDomainOwnershipTests(unittest.TestCase):
    def test_representative_authoring_objects_have_domain_owners(self):
        expected = {
            selectors.Anchor: "scpf.frontend.selectors",
            selectors.AxisLine: "scpf.frontend.selectors",
            scalars.Parameter: "scpf.frontend.scalars",
            configuration._Configuration: "scpf.frontend.configuration",
            scalars.Expression: "scpf.frontend.scalars",
            shape.Shape: "scpf.frontend.shape",
            shape.TypedShape: "scpf.frontend.shape",
            shape.feature: "scpf.frontend.shape",
            operations.BooleanShape: "scpf.frontend.operations",
            placement.TranslationShape: "scpf.frontend.placement",
            placement.AnchoredFeatureShape: "scpf.frontend.placement",
            modifiers.FilletShape: "scpf.frontend.modifiers",
            patterns.RectangularPatternShape: "scpf.frontend.patterns",
            presentation.AppearanceAssignmentShape: "scpf.frontend.presentation",
            history.ExportedFeatureShape: "scpf.frontend.history",
            sheet_metal.SheetFoldShape: "scpf.frontend.sheet_metal",
            sheet_metal.SheetBaseShape: "scpf.frontend.sheet_metal",
            sketch.Sketch: "scpf.frontend.sketch",
            sketch.StandaloneSketchExtrusionShape: "scpf.frontend.sketch",
            profiles.Rectangle2D: "scpf.frontend.profiles",
            profiles.RectangleProfileShape: "scpf.frontend.profiles",
            primitives.Box: "scpf.frontend.primitives",
            primitives.Primitive: "scpf.frontend.primitives",
            bounds._AxisAlignedBounds: "scpf.bounds",
            primitives.BoxPrimitive: "scpf.frontend.primitives",
            features.Hole: "scpf.frontend.features",
            features.HoleFeatureShape: "scpf.frontend.features",
        }
        for implementation, module in expected.items():
            with self.subTest(implementation=implementation):
                self.assertEqual(implementation.__module__, module)

    def test_feature_profile_and_sketch_owners_create_no_raw_tagged_results(self):
        for module in (features, profiles, sketch):
            source = inspect.getsource(module)
            with self.subTest(module=module.__name__):
                self.assertNotIn("return Shape(", source)
                self.assertNotIn("= Shape(", source)

    def test_shape_facade_does_not_create_new_raw_tagged_results(self):
        source = inspect.getsource(shape.Shape)
        self.assertNotIn("return Shape(", source)

    def test_shape_facade_does_not_read_compatibility_snapshot_as_state(self):
        tree = ast.parse(textwrap.dedent(inspect.getsource(shape.Shape)))
        violations = []
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Name)
                and node.value.id == "self"
                and node.attr in {"kind", "data"}
                and isinstance(node.ctx, ast.Load)
            ):
                violations.append((node.lineno, node.attr))
        self.assertEqual(violations, [])

    def test_shape_method_implementation_helpers_have_domain_owners(self):
        expected = {
            operations._boolean_shape: "scpf.frontend.operations",
            operations._transform_shape: "scpf.frontend.operations",
            placement._move_shape: "scpf.frontend.placement",
            placement._at_shape: "scpf.frontend.placement",
            modifiers._fillet_shape: "scpf.frontend.modifiers",
            patterns._rectangular_pattern_shape: "scpf.frontend.patterns",
            presentation._appearance_shape: "scpf.frontend.presentation",
            history._export_feature_shape: "scpf.frontend.history",
            sheet_metal._fold_shape: "scpf.frontend.sheet_metal",
        }
        for implementation, module in expected.items():
            with self.subTest(implementation=implementation.__name__):
                self.assertEqual(implementation.__module__, module)

    def test_public_scpf_and_core_facades_export_same_objects(self):
        names = (
            "Parameter",
            "Anchor",
            "Axis",
            "AxisLine",
            "Edges",
            "Shape",
            "Rectangle2D",
            "RoundedRectangle2D",
            "Box",
            "Cylinder",
            "Cone",
            "Hole",
            "CounterboreHole",
            "feature",
        )
        for name in names:
            with self.subTest(name=name):
                self.assertIs(getattr(scpf, name), getattr(core, name))

    def test_private_core_compatibility_names_point_to_domain_owners(self):
        expected = {
            "_pv": scalars._pv,
            "_dim_add": scalars._dim_add,
            "_native_dependencies": scalars._native_dependencies,
            "_direction_selector": selectors._direction_selector,
            "_feature_edge_selection": selectors._feature_edge_selection,
            "_shape": shape._shape,
            "_box_corner_from_anchor": bounds._box_corner_from_anchor,
            "_hole_spec": features._hole_spec,
        }
        for name, implementation in expected.items():
            with self.subTest(name=name):
                self.assertIs(getattr(core, name), implementation)

    def test_bounds_owner_has_no_frontend_or_backend_dependency(self):
        tree = ast.parse(inspect.getsource(bounds))
        violations = []
        forbidden = {"frontend", "backends", "compiler", "replay"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    parts = alias.name.split(".")
                    if parts[0] == "scpf" and len(parts) > 1 and parts[1] in forbidden:
                        violations.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                root = module.split(".", 1)[0]
                if (
                    (node.level and root in forbidden)
                    or module.startswith("scpf.") and module.split(".")[1] in forbidden
                ):
                    violations.append(module)
        self.assertEqual(violations, [])

    def test_primitive_owner_has_no_procedural_anchor_helpers(self):
        source = inspect.getsource(primitives)
        for name in (
            "_box_corner_from_anchor",
            "_primitive_center_from_anchor",
            "_cylinder_base_from_anchor",
            "_cone_base_from_anchor",
            "_sphere_center_from_anchor",
        ):
            with self.subTest(name=name):
                self.assertNotIn(f"def {name}(", source)

    def test_core_defines_no_frontend_implementation_objects(self):
        owned = {
            name
            for name, value in vars(core).items()
            if (
                inspect.isclass(value) or inspect.isfunction(value)
            )
            and getattr(value, "__module__", None) == "scpf.core"
        }
        self.assertEqual(owned, set())


if __name__ == "__main__":
    unittest.main()
