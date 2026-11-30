"""Frontend ownership and compatibility-facade contracts."""

import ast
import inspect
from pathlib import Path
import textwrap
import unittest

import scpf
import scpf.bounds as bounds
import scpf.core as core
import scpf.configurations as configurations
import scpf.model_objects as model_objects
from scpf.frontend import (
    configuration,
    features,
    history,
    model_components,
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

    def test_frontend_has_one_shape_base(self):
        frontend_root = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "scpf"
            / "frontend"
        )
        offenders = []
        for source_path in sorted(frontend_root.glob("*.py")):
            source = source_path.read_text(encoding="utf-8")
            if "TypedShape" in source:
                offenders.append(source_path.name)
        self.assertEqual(offenders, [])
        self.assertFalse(hasattr(shape, "TypedShape"))

    def test_feature_profile_and_sketch_owners_create_no_raw_tagged_results(self):
        for module in (features, profiles, sketch):
            source = inspect.getsource(module)
            with self.subTest(module=module.__name__):
                self.assertNotIn("return Shape(", source)
                self.assertNotIn("= Shape(", source)

    def test_shape_facade_does_not_create_new_raw_tagged_results(self):
        source = inspect.getsource(shape.Shape)
        self.assertNotIn("return Shape(", source)

    def test_frontend_has_no_retired_native_joint_origin_helpers(self):
        retired = (
            "_anchor_origin",
            "_corner_origin_points",
            "_corner_native_x",
            "_corner_normal",
        )
        for name in retired:
            with self.subTest(name=name):
                self.assertFalse(hasattr(model_components, name))
                self.assertFalse(hasattr(model_objects, name))

    def test_shape_base_has_no_model_hierarchy_fallback(self):
        self.assertNotIn("__getattr__", shape.Shape.__dict__)

    def test_shape_base_has_no_primitive_placement_protocol(self):
        self.assertFalse(hasattr(shape.Shape, "_alignment_center"))
        self.assertFalse(hasattr(shape.Shape, "_place_at_coordinates"))
        self.assertTrue(hasattr(primitives.Primitive, "_alignment_center"))
        self.assertTrue(hasattr(primitives.Primitive, "_place_at_coordinates"))

    def test_shape_base_has_no_tagged_state(self):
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

    def test_shape_method_services_have_domain_owners(self):
        expected = {
            operations._csg_operand: "scpf.frontend.operations",
            placement._shape_center: "scpf.frontend.placement",
            placement._at_shape: "scpf.frontend.placement",
            placement._anchor_to_shape: "scpf.frontend.placement",
            configuration._configure_model: "scpf.frontend.configuration",
            sheet_metal._fixed_xyz_points: "scpf.frontend.sheet_metal",
        }
        for implementation, module in expected.items():
            with self.subTest(implementation=implementation.__name__):
                self.assertEqual(implementation.__module__, module)

    def test_shape_facade_private_delegation_is_service_only(self):
        tree = ast.parse(textwrap.dedent(inspect.getsource(shape.Shape)))
        imported_private = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                imported_private.update(
                    alias.name
                    for alias in node.names
                    if alias.name.startswith("_")
                )

        self.assertEqual(
            imported_private,
            {
                "_csg_operand",
                "_configure_model",
                "_at_shape",
                "_on_shape",
                "_attach_shape",
            },
        )

    def test_typed_domain_owners_have_no_pass_through_factories(self):
        removed = {
            patterns: (
                "_rectangular_pattern_shape",
                "_circular_pattern_shape",
            ),
            modifiers: (
                "_fillet_shape",
                "_chamfer_shape",
                "_shell_shape",
            ),
            presentation: (
                "_material_shape",
                "_appearance_shape",
            ),
            history: ("_export_feature_shape",),
            operations: (
                "_boolean_shape",
                "_transform_shape",
                "_taper_box",
            ),
            placement: ("_move_shape",),
            sheet_metal: (
                "_contour_flange_shape",
                "_flange_shape",
                "_perforate_shape",
                "_path_flange_shape",
                "_hem_shape",
                "_fold_shape",
            ),
        }
        for module, names in removed.items():
            source = inspect.getsource(module)
            for name in names:
                with self.subTest(module=module.__name__, name=name):
                    self.assertNotIn(f"def {name}(", source)

    def test_retired_shape_domain_compatibility_facades_do_not_return(self):
        owners = {
            "_shape_center": placement,
            "_pattern_count": patterns,
            "_pattern_angle": patterns,
            "_circular_pattern_axis": patterns,
            "_feature_pattern_sources": patterns,
        }
        for name, owner in owners.items():
            with self.subTest(name=name):
                self.assertTrue(hasattr(owner, name))
                self.assertFalse(hasattr(shape, name))
                self.assertFalse(hasattr(core, name))

    def test_core_does_not_reexport_private_shape_internals(self):
        names = (
            "_shape_contains",
            "_feature_history_step_count",
            "_FeatureHandle",
            "_FeatureScope",
            "_shape",
        )
        for name in names:
            with self.subTest(name=name):
                self.assertTrue(hasattr(shape, name))
                self.assertFalse(hasattr(core, name))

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
        }
        for name, implementation in expected.items():
            with self.subTest(name=name):
                self.assertIs(getattr(core, name), implementation)

    def test_core_does_not_reexport_private_geometry_owner_helpers(self):
        owners = {
            "_slot_point": profiles,
            "_slot_points_equal": profiles,
            "_slot_width": profiles,
            "_box_corner_from_anchor": bounds,
            "_primitive_center_from_anchor": bounds,
            "_cylinder_base_from_anchor": bounds,
            "_cone_base_from_anchor": bounds,
            "_sphere_center_from_anchor": bounds,
            "_hole_spec": features,
            "_validate_hole_direction": features,
            "_hole_feature": features,
        }
        for name, owner in owners.items():
            with self.subTest(name=name):
                self.assertTrue(hasattr(owner, name))
                self.assertFalse(hasattr(core, name))

    def test_package_root_imports_canonical_owners_not_compatibility_facades(self):
        package_root = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "scpf"
            / "__init__.py"
        )
        tree = ast.parse(package_root.read_text(encoding="utf-8"))
        facades = {
            "core",
            "model_objects",
            "configurations",
            "explicit_sketch",
        }
        violations = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in facades or alias.name in {
                        f"scpf.{name}" for name in facades
                    }:
                        violations.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if module in facades or module in {
                    f"scpf.{name}" for name in facades
                }:
                    violations.append(module)
                elif module in {"", "scpf"}:
                    for alias in node.names:
                        if alias.name in facades:
                            violations.append(alias.name)
        self.assertEqual(violations, [])

    def test_core_compatibility_facade_is_not_an_internal_dependency(self):
        source_root = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "scpf"
        )
        offenders = []
        for source_path in sorted(source_root.rglob("*.py")):
            relative = source_path.relative_to(source_root)
            if str(relative) == "__init__.py":
                continue
            tree = ast.parse(source_path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    if any(
                        alias.name == "scpf.core"
                        for alias in node.names
                    ):
                        offenders.append(str(relative))
                elif isinstance(node, ast.ImportFrom):
                    imports_core = node.module in {"core", "scpf.core"}
                    imports_core = imports_core or (
                        node.module in {None, "scpf"}
                        and any(alias.name == "core" for alias in node.names)
                    )
                    if imports_core:
                        offenders.append(str(relative))
        self.assertEqual(sorted(set(offenders)), [])

    def test_model_objects_facade_is_not_an_internal_dependency(self):
        source_root = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "scpf"
        )
        offenders = []
        for source_path in sorted(source_root.rglob("*.py")):
            relative = source_path.relative_to(source_root)
            if str(relative) == "__init__.py":
                continue
            tree = ast.parse(source_path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    if any(
                        alias.name == "scpf.model_objects"
                        for alias in node.names
                    ):
                        offenders.append(str(relative))
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    imports_facade = module in {
                        "model_objects",
                        "scpf.model_objects",
                    }
                    if imports_facade:
                        offenders.append(str(relative))
        self.assertEqual(sorted(set(offenders)), [])

    def test_frontend_does_not_import_core_compatibility_facade(self):
        frontend_root = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "scpf"
            / "frontend"
        )
        offenders = []
        for source_path in sorted(frontend_root.rglob("*.py")):
            tree = ast.parse(source_path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.ImportFrom)
                    and node.module == "core"
                ):
                    offenders.append(
                        str(source_path.relative_to(frontend_root))
                    )
        self.assertEqual(offenders, [])

    def test_semantic_ir_does_not_import_core_compatibility_facade(self):
        ir_root = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "scpf"
            / "ir"
        )
        offenders = []
        for source_path in sorted(ir_root.rglob("*.py")):
            tree = ast.parse(source_path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.ImportFrom)
                    and node.module == "core"
                ):
                    offenders.append(
                        str(source_path.relative_to(ir_root))
                    )
        self.assertEqual(offenders, [])

    def test_solidcraft_backend_does_not_import_core_compatibility_facade(self):
        backend_root = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "scpf"
            / "backends"
            / "solidcraft"
        )
        offenders = []
        for source_path in sorted(backend_root.rglob("*.py")):
            tree = ast.parse(source_path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.ImportFrom)
                    and node.module == "core"
                ):
                    offenders.append(
                        str(source_path.relative_to(backend_root))
                    )
        self.assertEqual(offenders, [])

    def test_mitcad_backend_does_not_import_core_compatibility_facade(self):
        backend_root = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "scpf"
            / "backends"
            / "mitcad"
        )
        offenders = []
        for source_path in sorted(backend_root.rglob("*.py")):
            tree = ast.parse(source_path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.ImportFrom)
                    and node.module == "core"
                ):
                    offenders.append(
                        str(source_path.relative_to(backend_root))
                    )
        self.assertEqual(offenders, [])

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

    def test_configurations_facade_defines_no_implementation_objects(self):
        owned = {
            name
            for name, value in vars(configurations).items()
            if (
                inspect.isclass(value) or inspect.isfunction(value)
            )
            and getattr(value, "__module__", None) == "scpf.configurations"
        }
        self.assertEqual(owned, set())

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
