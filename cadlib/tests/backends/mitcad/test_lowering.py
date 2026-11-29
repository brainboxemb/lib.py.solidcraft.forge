"""Mitcad backend tests consume semantic IR, never authoring objects."""
import unittest

from scpf.backends import get_backend
from scpf.backends.mitcad import compile_ir
from scpf.compiler import ModelError
from scpf.ir import (
    BoxIR,
    CylinderIR,
    FaceSetIR,
    LegacyShapeIR,
    ModelIR,
    PlacementIR,
    ShellIR,
)

from .._support import fixture_json, persisted_design, persisted_model


class MitcadIRLoweringTests(unittest.TestCase):
    def test_persisted_supported_models_lower_deterministically(self):
        for fixture, name in (
            ("simple_box", "SimpleBox"),
            ("circle_negative_extrude", "NegativeCircleExtrude"),
        ):
            with self.subTest(fixture=fixture):
                model = persisted_model(fixture)
                first = compile_ir(model, name)
                second = compile_ir(model, name)
                self.assertEqual(
                    first,
                    fixture_json(fixture, "model.mitcad.json"),
                )
                self.assertEqual(second, first)

    def test_centered_box_ir_uses_native_symmetric_height(self):
        model = ModelIR(
            root=PlacementIR(
                primitive=BoxIR(40, 30, 10),
                point=(0, 0, 0),
                anchor=(0, 0, 0),
                explicit=False,
            ),
            parameters=(),
        )
        feature = compile_ir(model, "CenteredBox")["commands"][-1]["def"]
        self.assertEqual(feature["corner"], [-20.0, -15.0])
        self.assertTrue(feature["symmetric"])

    def test_axially_offset_cylinder_ir_fails_closed(self):
        model = ModelIR(
            root=PlacementIR(
                primitive=CylinderIR(height=20, diameter=10, axis="Z"),
                point=(8, -5, 3),
                anchor=(0, 0, 0),
                explicit=True,
            ),
            parameters=(),
        )
        with self.assertRaisesRegex(
            ModelError,
            "axial coordinate on the origin plane",
        ):
            compile_ir(model, "AxiallyOffsetCylinder")

    def test_cylinder_ir_lowers_without_frontend_authoring(self):
        model = ModelIR(
            root=PlacementIR(
                primitive=CylinderIR(height=12, diameter=20, axis="Z"),
                point=(0, 0, 0),
                anchor=(0, 0, 0),
                explicit=False,
            ),
            parameters=(),
        )
        document = compile_ir(model, "Pin")
        self.assertEqual(document["format"], "scpf-mitcad")
        self.assertEqual(document["backend"], "mitcad")
        self.assertEqual(document["commands"][-1]["cmd"], "add_feature")

    def test_unqualified_semantic_nodes_fail_closed(self):
        shell = ModelIR(
            root=ShellIR(
                base=PlacementIR(
                    primitive=BoxIR(20, 20, 10),
                    point=(0, 0, 0),
                    anchor=(0, 0, 0),
                    explicit=False,
                ),
                thickness=2,
                open_faces=FaceSetIR(("top",)),
            ),
            parameters=(),
        )
        with self.assertRaisesRegex(ModelError, "does not support Forge IR node"):
            compile_ir(shell, "Shell")

        legacy = ModelIR(
            root=LegacyShapeIR(
                shape=None,
                source_kind="translated",
            ),
            parameters=(),
        )
        with self.assertRaisesRegex(
            ModelError,
            "no qualified semantic IR lowering exists",
        ):
            compile_ir(legacy, "Legacy")

    def test_persisted_unsupported_configuration_fails_closed(self):
        with self.assertRaisesRegex(
            ModelError,
            "initially suppressed named features",
        ):
            compile_ir(
                persisted_model("configured_boolean"),
                "ConfiguredBoolean",
            )


    def test_persisted_configured_assembly_fails_closed_at_backend_boundary(self):
        with self.assertRaisesRegex(
            ModelError,
            "does not support configured AssemblyIR",
        ):
            get_backend("mitcad").compile_design(
                persisted_design("configured_assembly"),
                "ConfiguredAssembly",
            )


if __name__ == "__main__":
    unittest.main()
