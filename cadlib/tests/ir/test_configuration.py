"""OO configuration authoring -> semantic IR contracts."""
import unittest

from copy import copy

from scpf import (
    Anchor,
    Axis,
    AxisLine,
    Box,
    Cylinder,
    Parameter,
    Polygon2D,
    Sketch,
    Sphere,
    feature,
)
from scpf.ir import (
    BooleanIR,
    ConfigurationIR,
    FeatureRefIR,
    NamedFeatureIR,
    ParameterColumnIR,
    ParameterDriveIR,
    PlacementIR,
    RevolveIR,
    SuppressionColumnIR,
    TranslationIR,
    normalize_model,
    normalize_shape,
    resolve_feature_ref,
)


class ConfigurationAuthoringIRTests(unittest.TestCase):
    def test_named_feature_identity_is_semantic(self):
        body = Box(30, 30, 10)
        cutter = Cylinder(d=6, h=12)
        with feature("service_bore", suppressed=True):
            body = body - cutter

        model = normalize_model(body)
        self.assertEqual(len(model.named_features), 1)
        named = model.named_features[0]
        self.assertIsInstance(named, NamedFeatureIR)
        self.assertEqual(named.name, "service_bore")
        self.assertTrue(named.suppressed)
        self.assertEqual(named.feature, FeatureRefIR(path=("root",)))

    def test_suppression_configuration_references_semantic_history(self):
        base = Box(30, 30, 10)
        cutter = Cylinder(d=6, h=12)
        design = base - cutter
        configured = design.configure(
            active="Cut",
            columns=(cutter,),
            rows={"Cut": (False,), "Solid": (True,)},
        )

        model = normalize_model(configured)
        self.assertIsInstance(model.root, BooleanIR)
        self.assertIsInstance(model.configuration, ConfigurationIR)
        column = model.configuration.columns[0]
        self.assertIsInstance(column, SuppressionColumnIR)
        self.assertEqual(column.feature, FeatureRefIR(path=("root", "tool")))
        rendered = repr(model.configuration).lower()
        for backend_word in ("uid", "command", "replay"):
            self.assertNotIn(backend_word, rendered)


    def test_presentation_preserves_named_cut_and_configuration_identity(self):
        base = Box(40, 24, 20) + Cylinder(d=8, h=20).at(-10, 0, 0)
        with Sketch(name="Stepped passage", plane="XY", offset=3) as profile:
            Polygon2D([(8, -12), (10, -12), (10, 12), (8, 12)], plane="XY")
        with feature("pass_through", suppressed=True) as passage:
            cut = base - profile.revolve(axis=AxisLine(Axis.Y, origin=(8, 0, 3)))
        final = (cut - Cylinder(d=3, h=30).at(-8, 0, 0)).with_material(
            "test polymer", density_g_cm3=1.2,
        ).with_appearance("#B80D0A")
        final.configure(
            active="Medium",
            columns=(passage,),
            rows={"Medium": (True,), "Large": (False,)},
        )
        model = normalize_model(final)
        expected = FeatureRefIR(path=("root", "base", "base", "target"))
        self.assertEqual(model.named_features[0].feature, expected)
        self.assertEqual(model.configuration.columns[0].feature, expected)
        self.assertIsInstance(resolve_feature_ref(model.root, expected), BooleanIR)
        self.assertIsInstance(resolve_feature_ref(model.root, expected).tool, RevolveIR)

    def test_presentation_does_not_accept_unrelated_suppression_source(self):
        final = Box(20, 20, 10).with_appearance("#B80D0A")
        final.configure(
            active="Keep",
            columns=(Cylinder(d=2, h=12),),
            rows={"Keep": (True,)},
        )
        with self.assertRaisesRegex(ValueError, "already-applied feature"):
            normalize_model(final)

    def test_parameter_drive_is_semantic_configuration_state(self):
        width = Parameter("width", 20)
        design = Box(width, 10, 5)
        design.configure(
            active="Normal",
            columns=(width,),
            rows={"Normal": ("20 mm",), "Wide": ("30 mm",)},
            drives={"Installed": (width, "25 mm")},
        )

        model = normalize_model(design)
        self.assertIsInstance(model.configuration.columns[0], ParameterColumnIR)
        self.assertEqual(
            model.configuration.drives,
            (ParameterDriveIR("Installed", "width", "25 mm"),),
        )



    def test_feature_references_follow_translation_and_boolean_history_roles(self):
        base = Box(30, 20, 10)
        bore = Cylinder(d=6, h=14)
        translated = (base - bore).move(x=10).configure(
            active="Cut",
            columns=(bore,),
            rows={"Cut": (False,), "Keep": (True,)},
        )
        model = normalize_model(translated)
        self.assertIsInstance(model.root, TranslationIR)
        reference = model.configuration.columns[0].feature
        self.assertEqual(
            reference,
            FeatureRefIR(path=("root", "body", "tool")),
        )
        self.assertIsInstance(
            resolve_feature_ref(model.root, reference),
            PlacementIR,
        )

        sphere = Sphere(20)
        extension = Box(30, 30, 20).move(x=18, z=10)
        joined = sphere + extension
        nested_bore = Cylinder(d=8, h=60, axis=Axis.X)
        cut = joined - nested_bore
        clip = Box(50, 50, 30).move(z=15)
        design = cut & clip

        configured_clip = design.configure(
            active="Clipped",
            columns=(clip,),
            rows={"Clipped": (False,), "Unclipped": (True,)},
        )
        clip_model = normalize_model(configured_clip)
        self.assertEqual(
            clip_model.configuration.columns[0].feature,
            FeatureRefIR(path=("root", "tool")),
        )

        bore_design = copy(design)
        object.__setattr__(bore_design, "_configuration", None)
        configured_bore = bore_design.configure(
            active="Bored",
            columns=(nested_bore,),
            rows={"Bored": (False,), "Solid": (True,)},
        )
        bore_model = normalize_model(configured_bore)
        self.assertEqual(
            bore_model.configuration.columns[0].feature,
            FeatureRefIR(path=("root", "target", "tool")),
        )

    def test_feature_reference_validation_rejects_non_members_and_invalid_roles(self):
        sphere = Sphere(20)
        extension = Box(30, 30, 20).move(x=18, z=10)
        bore = Cylinder(d=8, h=60, axis=Axis.X)
        clip = Box(50, 50, 30).move(z=15)
        design = ((sphere + extension) - bore) & clip

        unrelated = Box(2, 2, 2)
        configured = design.configure(
            active="Clipped",
            columns=(unrelated,),
            rows={"Clipped": (False,), "Unclipped": (True,)},
        )
        with self.assertRaisesRegex(
            ValueError,
            "not a member of the typed Boolean history",
        ):
            normalize_model(configured)

        model = normalize_shape(
            (sphere + extension) & clip
        )
        with self.assertRaisesRegex(ValueError, "not valid for"):
            resolve_feature_ref(
                model.root,
                FeatureRefIR(path=("root", "tool", "target")),
            )

    def test_revolve_suppression_configuration_uses_root_semantic_feature(self):
        axis_x = Parameter("axis_x", 8)
        axis_z = Parameter("axis_z", 3)
        panel = Box(40, 24, 20)
        with Sketch(
            name="Stepped pass through",
            plane="XY",
            offset=axis_z,
        ) as profile:
            Polygon2D(
                [
                    (axis_x, -12),
                    (axis_x + 2.25, -12),
                    (axis_x + 2.25, -9),
                    (axis_x + 1.85, -9),
                    (axis_x + 1.85, 9),
                    (axis_x + 2.25, 9),
                    (axis_x + 2.25, 12),
                    (axis_x, 12),
                ],
                plane="XY",
            )
        pass_through = profile.revolve(
            axis=AxisLine(
                Axis.Y,
                origin=(axis_x, 0, axis_z),
            ),
        )
        configured = (panel - pass_through).configure(
            active="Cut",
            columns=(pass_through,),
            rows={"Cut": (False,), "Suppressed": (True,)},
        )

        model = normalize_model(configured)
        self.assertIsInstance(model.root, RevolveIR)
        self.assertEqual(model.root.operation, "cut")
        self.assertEqual(
            model.configuration.columns[0].feature,
            FeatureRefIR(path=("root",)),
        )
        self.assertFalse(hasattr(model.configuration, "rules"))

        unrelated = Box(2, 2, 2)
        bad = (panel - pass_through).configure(
            active="Cut",
            columns=(unrelated,),
            rows={"Cut": (False,), "Suppressed": (True,)},
        )
        with self.assertRaisesRegex(
            ValueError,
            "not the authored root Revolve feature",
        ):
            normalize_model(bad)

if __name__ == "__main__":
    unittest.main()
