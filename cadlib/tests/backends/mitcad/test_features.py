"""Mitcad native feature-pattern lowering starts from semantic IR."""
from dataclasses import replace
import unittest

from scpf.backends.mitcad import compile_ir, compile_ir_with_dependencies
from scpf.compiler import ModelError
from scpf.core import Parameter
from scpf.ir import (
    CircleProfileIR,
    ExtrudeIR,
    FeatureRefIR,
    ModelIR,
    ParameterIR,
    PlaneIR,
    RectangleProfileIR,
    RectangularPatternIR,
    RegionIR,
    SketchIR,
    SketchSupportIR,
)


def anchored_hole_pattern(
    *,
    direction=(0, 1, 0),
    count=None,
    spacing=None,
):
    width = Parameter("width", 100)
    depth = Parameter("depth", 60)
    thickness = Parameter("thickness", 10)
    spacing = Parameter("spacing", 40) if spacing is None else spacing
    count = Parameter("copies", 2) if count is None else count

    base = ExtrudeIR(
        sketch=SketchIR(
            name="Base",
            plane=PlaneIR("XY"),
            profiles=(
                RectangleProfileIR(
                    width,
                    depth,
                    center=(width / 2, depth / 2),
                ),
            ),
        ),
        regions=(RegionIR(outer=0),),
        distance=thickness,
        direction="positive",
    )
    source_cut = ExtrudeIR(
        sketch=SketchIR(
            name="Hole",
            plane=PlaneIR("XY"),
            profiles=(
                CircleProfileIR(
                    8,
                    center=(width / 2, (depth - spacing) / 2),
                ),
            ),
            support=SketchSupportIR(target=base, parent="top"),
        ),
        regions=(RegionIR(outer=0),),
        distance=None,
        direction="negative",
        operation="cut",
        target=base,
        through_all=True,
    )
    pattern = RectangularPatternIR(
        base=source_cut,
        sources=(FeatureRefIR(("root",)),),
        direction1=direction,
        count1=count,
        spacing1=spacing,
    )
    parameters = [
        ParameterIR("width", 100),
        ParameterIR("depth", 60),
        ParameterIR("thickness", 10),
    ]
    if isinstance(spacing, Parameter):
        parameters.append(ParameterIR("spacing", spacing.value))
    if isinstance(count, Parameter):
        parameters.append(ParameterIR("copies", count.value, roles=("count",)))
    return ModelIR(root=pattern, parameters=tuple(parameters))


class MitcadFeaturePatternLoweringTests(unittest.TestCase):
    def test_rectangular_pattern_uses_logical_source_feature_binding(self):
        model = anchored_hole_pattern()
        document, dependencies = compile_ir_with_dependencies(
            model,
            "AnchoredHoles",
        )

        self.assertEqual(len(document["replay"]), 1)
        stage = document["replay"][0]
        self.assertEqual(stage["bind_single_body"], "body")
        self.assertEqual(stage["bind_face"]["face"]["normal"], [0, 0, 1])

        source = stage["commands"][-2]
        pattern = stage["commands"][-1]
        self.assertEqual(source["def"]["type"], "extrude")
        self.assertEqual(source["def"]["operation"], "cut")
        self.assertEqual(source["as"], "pattern_source")

        self.assertEqual(pattern["def"], {
            "type": "rectangular_pattern",
            "objects": {
                "type": "features",
                "features": [{"ref": "pattern_source.uid"}],
            },
            "direction1": {
                "axis": {"type": "origin", "axis": "y"},
                "quantity": "copies",
                "distance": "spacing",
            },
            "distance_type": "spacing",
        })
        self.assertIn("copies", dependencies)
        self.assertIn("spacing", dependencies)

    def test_rectangular_pattern_maps_positive_principal_axes(self):
        cases = (
            ((1, 0, 0), "x"),
            ((0, 1, 0), "y"),
            ((0, 0, 1), "z"),
        )
        for direction, axis in cases:
            with self.subTest(direction=direction):
                document = compile_ir(
                    anchored_hole_pattern(
                        direction=direction,
                        count=2,
                        spacing=40,
                    ),
                    "PatternAxis",
                )
                pattern = document["replay"][0]["commands"][-1]["def"]
                self.assertEqual(
                    pattern["direction1"]["axis"],
                    {"type": "origin", "axis": axis},
                )

    def test_rectangular_pattern_requires_root_source_identity(self):
        model = anchored_hole_pattern(count=2, spacing=40)
        root = replace(
            model.root,
            sources=(FeatureRefIR(("target",)),),
        )
        with self.assertRaisesRegex(ModelError, "root history feature"):
            compile_ir(
                ModelIR(root=root, parameters=model.parameters),
                "WrongPatternSource",
            )

    def test_rectangular_pattern_keeps_unqualified_controls_fail_closed(self):
        model = anchored_hole_pattern(count=2, spacing=40)
        cases = (
            replace(
                model.root,
                sources=(
                    FeatureRefIR(("root",)),
                    FeatureRefIR(("root",)),
                ),
            ),
            replace(
                model.root,
                direction2=(1, 0, 0),
                count2=2,
                spacing2=20,
            ),
            replace(model.root, alignment1="left"),
            replace(model.root, reversed1=True),
            replace(model.root, direction1=(1, 1, 0)),
        )
        for node in cases:
            with self.subTest(node=node):
                with self.assertRaises(ModelError):
                    compile_ir(
                        ModelIR(root=node, parameters=model.parameters),
                        "UnsupportedPattern",
                    )


if __name__ == "__main__":
    unittest.main()
