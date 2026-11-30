"""Canonical semantic-IR serialization and OO-invariant tests.

Round-trip tests operate on persisted fixture files. Shared primitive behavior
uses one type matrix; type-specific geometry semantics remain in their normal
frontend/IR tests.
"""
import copy
from dataclasses import is_dataclass
import json
import unittest

from scpf import Box, Cone, Cylinder, Ellipse2D, Parameter, Sketch, Sphere, Torus
from scpf.backends.mitcad import compile_ir as compile_mitcad_ir
from scpf.backends.solidcraft import compile_ir as compile_solidcraft_ir
from scpf.compiler import ModelError
from scpf.frontend.scalars import Expression
from scpf.ir import (
    BoxIR,
    CircleProfileIR,
    ConeIR,
    CylinderIR,
    EllipseProfileIR,
    ExtrudeIR,
    ModelIR,
    PlacementIR,
    PlaneIR,
    RegionIR,
    SEMANTIC_IR_VERSION,
    SemanticIRSerializationError,
    SketchEntityGraphIR,
    SketchIR,
    SketchSupportIR,
    SphereIR,
    TorusIR,
    dumps_model_ir,
    loads_model_ir,
    normalize_model,
    serialize_model_ir,
)
import scpf.ir.serialization as ir_serialization

from ._support import fixture_text, persisted_model


class SemanticIRSerializationTests(unittest.TestCase):
    def test_serialization_registry_contains_only_concrete_dataclasses(self):
        for node_type in ir_serialization._NODE_TYPES:
            with self.subTest(node_type=node_type):
                self.assertIsInstance(node_type, type)
                self.assertTrue(is_dataclass(node_type))

    def test_persisted_fixtures_round_trip_to_identical_canonical_json(self):
        for fixture in (
            "simple_box",
            "circle_negative_extrude",
            "configured_boolean",
        ):
            with self.subTest(fixture=fixture):
                expected = fixture_text(fixture, "model.ir.json")
                self.assertEqual(
                    dumps_model_ir(loads_model_ir(expected)),
                    expected,
                )

    def test_typed_primitives_share_one_round_trip_contract(self):
        cases = (
            ("box", Box(12, 10, 8), BoxIR),
            ("sphere", Sphere(6), SphereIR),
            ("torus", Torus(major=20, minor=5), TorusIR),
            ("cylinder", Cylinder(d=8, h=14), CylinderIR),
            ("cone", Cone(d=10, top_d=4, h=16), ConeIR),
        )
        for label, shape, expected_primitive in cases:
            with self.subTest(primitive=label):
                model = normalize_model(shape)
                canonical = dumps_model_ir(model)
                loaded = loads_model_ir(canonical)
                self.assertEqual(dumps_model_ir(loaded), canonical)
                self.assertIsInstance(loaded.root, PlacementIR)
                self.assertIsInstance(
                    loaded.root.primitive,
                    expected_primitive,
                )

    def test_persisted_torus_fails_closed_in_unqualified_backend(self):
        model = loads_model_ir(
            dumps_model_ir(normalize_model(Torus(major=20, minor=5)))
        )
        with self.assertRaisesRegex(
            ModelError,
            "does not support placed Forge IR primitive.*TorusIR",
        ):
            compile_mitcad_ir(model, "Torus")

    def test_ellipse_profile_round_trips_through_semantic_persistence(self):
        width = Parameter("ellipse_width", 50)
        with Sketch(name="Ellipse", plane="XY") as sketch:
            Ellipse2D(width, 30)
        model = normalize_model(sketch.extrude(12))
        canonical = dumps_model_ir(model)
        loaded = loads_model_ir(canonical)

        self.assertEqual(dumps_model_ir(loaded), canonical)
        self.assertIsInstance(loaded.root, ExtrudeIR)
        self.assertIsInstance(
            loaded.root.sketch.profiles[0],
            EllipseProfileIR,
        )

    def test_symbolic_expression_persists_typed_scalar_semantics(self):
        size = Parameter("size", 40)
        model = normalize_model(Box(size / 2 + 3, 20, 10))
        canonical = dumps_model_ir(model)

        self.assertIn('"$scalar": "expression"', canonical)
        self.assertIn('"$type": "ScalarBinaryIR"', canonical)

        loaded = loads_model_ir(canonical)
        self.assertEqual(dumps_model_ir(loaded), canonical)
        self.assertEqual(
            compile_solidcraft_ir(loaded, "ExpressionBox"),
            compile_solidcraft_ir(model, "ExpressionBox"),
        )

    def test_attached_semantic_target_uses_value_not_python_identity(self):
        target = PlacementIR(
            primitive=BoxIR(20, 20, 5),
            point=(0, 0, 0),
            anchor=(0, 0, -1),
        )
        profile = CircleProfileIR(diameter=4)
        sketch = SketchIR(
            name="Hole",
            plane=PlaneIR("XY"),
            profiles=(profile,),
            support=SketchSupportIR(target=target, parent="top"),
            graph=SketchEntityGraphIR(entities=(profile,)),
        )
        model = ModelIR(
            root=ExtrudeIR(
                sketch=sketch,
                regions=(RegionIR(outer=0),),
                distance=5,
                direction="positive",
                operation="cut",
                target=target,
            ),
            parameters=(),
        )

        loaded = loads_model_ir(dumps_model_ir(model))
        self.assertEqual(
            loaded.root.target,
            loaded.root.sketch.support.target,
        )
        self.assertIsNot(
            loaded.root.target,
            loaded.root.sketch.support.target,
        )

    def test_invalid_format_version_and_node_type_fail_closed(self):
        document = serialize_model_ir(persisted_model("simple_box"))

        wrong_version = copy.deepcopy(document)
        wrong_version["version"] = SEMANTIC_IR_VERSION + 1
        with self.assertRaisesRegex(
            SemanticIRSerializationError,
            "unsupported semantic IR version",
        ):
            loads_model_ir(json.dumps(wrong_version))

        unknown = copy.deepcopy(document)
        unknown["model"]["fields"]["root"]["$type"] = "BackendBox"
        with self.assertRaisesRegex(
            SemanticIRSerializationError,
            "unknown semantic IR node type",
        ):
            loads_model_ir(json.dumps(unknown))

    def test_text_only_expression_cannot_be_serialized(self):
        size = Parameter("size", 40)
        text_only = Expression(
            20,
            "size / 2",
            (size,),
        )
        model = normalize_model(Box(text_only, 20, 10))
        with self.assertRaisesRegex(
            SemanticIRSerializationError,
            "compatibility-only expression text",
        ):
            dumps_model_ir(model)


if __name__ == "__main__":
    unittest.main()
