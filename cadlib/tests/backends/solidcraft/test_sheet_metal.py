"""SolidCraft sheet-metal lowering starts at semantic IR."""
import unittest

from scpf.backends.solidcraft import compile_ir
from scpf.compiler import ModelError
from scpf.core import Parameter
from scpf.ir import (
    BoxIR,
    ModelIR,
    ParameterIR,
    PlacementIR,
    PlaneIR,
    RectangleProfileIR,
    SheetBaseIR,
    SheetContourFlangeIR,
    SheetEdgeFlangeIR,
    SheetFoldIR,
    SheetHemIR,
    SheetPathFlangeIR,
    SheetPerforateIR,
    SheetRuleIR,
    SketchChainIR,
    SketchChainSegmentIR,
    SketchIR,
)


def rectangle_blank(rule):
    return SheetBaseIR(
        blank=SketchIR(
            name="Blank",
            plane=PlaneIR("XY"),
            profiles=(RectangleProfileIR(80, 40),),
        ),
        rule=rule,
    )


def line_path(name="Path"):
    return SketchChainIR(
        name=name,
        plane=PlaneIR("XZ"),
        segments=(
            SketchChainSegmentIR("line", (40, 2), (40, 14)),
            SketchChainSegmentIR("line", (40, 14), (52, 14)),
        ),
        closed=False,
    )


class SolidCraftSheetMetalLoweringTests(unittest.TestCase):
    def test_rule_base_and_fold_preserve_parameter_roles(self):
        thickness = Parameter("thickness", 2)
        radius = Parameter("bend_radius", 2)
        k_factor = Parameter("k_factor", 0.5)
        angle = Parameter("bend_angle", 90)
        base = rectangle_blank(
            SheetRuleIR(
                "Qualification Sheet",
                thickness,
                radius,
                k_factor,
            )
        )
        root = SheetFoldIR(
            base=base,
            line=((20, -20, 0), (20, 20, 0)),
            angle=angle,
            fixed=(-30, 0, 0),
        )
        document = compile_ir(
            ModelIR(
                root=root,
                parameters=(
                    ParameterIR("thickness", 2),
                    ParameterIR("bend_radius", 2),
                    ParameterIR("k_factor", 0.5, ("ratio",)),
                    ParameterIR("bend_angle", 90, ("angle",)),
                ),
            ),
            "SheetFold",
        )
        commands = document["commands"]
        units = {
            row["params"]["name"]: row["params"]["unit"]
            for row in commands
            if row["command"] == "parameters.add"
        }
        self.assertEqual(
            units,
            {
                "thickness": "mm",
                "bend_radius": "mm",
                "k_factor": "",
                "bend_angle": "deg",
            },
        )

        rule = next(
            row["params"]
            for row in commands
            if row["command"] == "sheet.manage_rules"
        )
        self.assertEqual(rule["thickness"], "thickness")
        self.assertEqual(rule["bend_radius"], "bend_radius")
        self.assertEqual(rule["k_factor"], "k_factor")

        base_command = next(
            row["params"]
            for row in commands
            if row["command"] == "sheet.flange"
            and row["params"].get("type") == "base"
        )
        self.assertEqual(base_command["sketch"], "Blank")
        self.assertEqual(base_command["rule"], "Qualification Sheet")

        fold = next(
            row["params"]
            for row in commands
            if row["command"] == "sheet.fold"
        )
        self.assertEqual(fold["angle"], "bend_angle")
        self.assertEqual(fold["points"], [[20, -20, 0], [20, 20, 0]])
        self.assertEqual(fold["fixed"], [-30, 0, 0])

    def test_fold_accepts_semantic_sketch_line_with_symbolic_points(self):
        depth = Parameter("depth", 40)
        fold_line = SketchChainIR(
            name="Fold line",
            plane=PlaneIR("XY"),
            segments=(
                SketchChainSegmentIR(
                    "line",
                    (20, -(depth / 2)),
                    (20, depth / 2),
                ),
            ),
            closed=False,
        )
        root = SheetFoldIR(
            base=rectangle_blank(SheetRuleIR("Rule", 2, 2, 0.5)),
            line=fold_line,
            angle=90,
            fixed=(-30, 0, 0),
        )
        commands = compile_ir(
            ModelIR(
                root=root,
                parameters=(ParameterIR("depth", 40),),
            ),
            "AssociativeFold",
        )["commands"]

        line = next(
            row for row in commands
            if row["command"] == "sketch.line"
        )
        self.assertEqual(
            line["params"]["points"],
            [[20, "-(depth / 2)"], [20, "depth / 2"]],
        )
        fold = commands[-1]["params"]
        self.assertEqual(fold["sketch"], "Fold line")
        self.assertEqual(fold["curve"], "l1")
        self.assertNotIn("points", fold)

    def test_sheet_continuation_feature_matrix_lowers_native_history(self):
        rule = SheetRuleIR("Rule", 2, 2, 0.5)
        builders = (
            (
                "edge",
                SheetEdgeFlangeIR(
                    base=rectangle_blank(rule),
                    edges=((40, -10, 2), (40, 10, 2)),
                    height=18,
                    angle=95,
                    height_from="inner",
                    position="material_outside",
                    flip=True,
                ),
                "sheet.flange",
                {
                    "type": "edge",
                    "height": 18,
                    "angle": 95,
                    "height_from": "inner",
                    "position": "material_outside",
                    "flip": True,
                },
            ),
            (
                "hem",
                SheetHemIR(
                    base=rectangle_blank(rule),
                    edges=((40, -10, 2), (40, 10, 2)),
                    length=12,
                    gap=4,
                    flip=True,
                ),
                "sheet.hem",
                {"length": 12, "gap": 4, "flip": True},
            ),
            (
                "perforate",
                SheetPerforateIR(
                    base=rectangle_blank(rule),
                    diameter=5,
                    pitch=8,
                    margin=3,
                    pattern="square",
                ),
                "sheet.perforate",
                {
                    "diameter": 5,
                    "pitch": 8,
                    "margin": 3,
                    "pattern": "square",
                },
            ),
            (
                "path",
                SheetPathFlangeIR(
                    base=rectangle_blank(rule),
                    edge=(40, 0, 2),
                    path=line_path(),
                    radius=3,
                ),
                "sheet.path_flange",
                {
                    "edge": [40, 0, 2],
                    "sketch": "Path",
                    "radius": 3,
                },
            ),
        )
        for label, root, command_name, expected in builders:
            with self.subTest(feature=label):
                commands = compile_ir(
                    ModelIR(root=root, parameters=()),
                    f"Sheet{label.title()}",
                )["commands"]
                params = [
                    row["params"]
                    for row in commands
                    if row["command"] == command_name
                ][-1]
                for key, value in expected.items():
                    self.assertEqual(params[key], value)
                if label == "path":
                    self.assertEqual(params["curves"], "$contour_curves_2")
                    line_commands = [
                        row for row in commands
                        if row["command"] == "sketch.line"
                    ]
                    self.assertEqual(
                        line_commands[0]["bind"],
                        {"$contour_curves_1": "curves"},
                    )
                    self.assertEqual(
                        line_commands[1]["bind"]["$contour_curves_2"]["prepend"],
                        "$contour_curves_1",
                    )

    def test_sheet_continuation_parameters_keep_typed_native_roles(self):
        flange_height = Parameter("flange_height", 18)
        flange_angle = Parameter("flange_angle", 95)
        hem_length = Parameter("hem_length", 12)
        hem_gap = Parameter("hem_gap", 4)
        path_radius = Parameter("path_radius", 3)
        perforation_diameter = Parameter("perforation_diameter", 5)
        perforation_pitch = Parameter("perforation_pitch", 8)
        perforation_margin = Parameter("perforation_margin", 6)

        rule = SheetRuleIR("Rule", 2, 2, 0.5)
        cases = (
            (
                SheetEdgeFlangeIR(
                    base=rectangle_blank(rule),
                    edges=((40, 0, 2),),
                    height=flange_height,
                    angle=flange_angle,
                ),
                (
                    ParameterIR("flange_height", 18),
                    ParameterIR("flange_angle", 95, ("angle",)),
                ),
                "sheet.flange",
                {"height": "flange_height", "angle": "flange_angle"},
            ),
            (
                SheetHemIR(
                    base=rectangle_blank(rule),
                    edges=((40, 0, 2),),
                    length=hem_length,
                    gap=hem_gap,
                ),
                (
                    ParameterIR("hem_length", 12),
                    ParameterIR("hem_gap", 4),
                ),
                "sheet.hem",
                {"length": "hem_length", "gap": "hem_gap"},
            ),
            (
                SheetPathFlangeIR(
                    base=rectangle_blank(rule),
                    edge=(40, 0, 2),
                    path=line_path(),
                    radius=path_radius,
                ),
                (ParameterIR("path_radius", 3),),
                "sheet.path_flange",
                {"radius": "path_radius"},
            ),
            (
                SheetPerforateIR(
                    base=rectangle_blank(rule),
                    diameter=perforation_diameter,
                    pitch=perforation_pitch,
                    margin=perforation_margin,
                    pattern="square",
                ),
                (
                    ParameterIR("perforation_diameter", 5),
                    ParameterIR("perforation_pitch", 8),
                    ParameterIR("perforation_margin", 6),
                ),
                "sheet.perforate",
                {
                    "diameter": "perforation_diameter",
                    "pitch": "perforation_pitch",
                    "margin": "perforation_margin",
                    "pattern": "square",
                },
            ),
        )

        for root, parameters, command_name, expected in cases:
            with self.subTest(command=command_name):
                commands = compile_ir(
                    ModelIR(root=root, parameters=parameters),
                    "ParametricSheet",
                )["commands"]
                params = [
                    row["params"]
                    for row in commands
                    if row["command"] == command_name
                ][-1]
                for key, value in expected.items():
                    self.assertEqual(params[key], value)

    def test_associative_fold_line_keeps_symbolic_chain_and_curve_reference(self):
        depth = Parameter("depth", 40)
        fold_line = SketchChainIR(
            name="Fold line",
            plane=PlaneIR("XY"),
            segments=(
                SketchChainSegmentIR(
                    "line",
                    (20, -(depth / 2)),
                    (20, depth / 2),
                ),
            ),
            closed=False,
        )
        root = SheetFoldIR(
            base=rectangle_blank(SheetRuleIR("Rule", 2, 2, 0.5)),
            line=fold_line,
            angle=90,
            fixed=(-30, 0, 0),
        )
        commands = compile_ir(
            ModelIR(
                root=root,
                parameters=(ParameterIR("depth", 40),),
            ),
            "AssociativeFold",
        )["commands"]
        line = next(
            row for row in commands
            if row["command"] == "sketch.line"
        )
        self.assertEqual(
            line["params"]["points"],
            [[20, "-(depth / 2)"], [20, "depth / 2"]],
        )
        self.assertEqual(line["params"]["ids"], ["l1"])
        fold = commands[-1]
        self.assertEqual(fold["command"], "sheet.fold")
        self.assertEqual(fold["params"]["sketch"], "Fold line")
        self.assertEqual(fold["params"]["curve"], "l1")
        self.assertNotIn("points", fold["params"])

    def test_contour_flange_binds_open_chain_curves(self):
        contour = SketchChainIR(
            name="Contour",
            plane=PlaneIR("XZ"),
            segments=(
                SketchChainSegmentIR("line", (0, 0), (0, 20)),
                SketchChainSegmentIR("line", (0, 20), (12, 20)),
            ),
            closed=False,
        )
        root = SheetContourFlangeIR(
            contour=contour,
            distance=30,
            rule=SheetRuleIR("Contour Rule", 2, 2, 0.5),
            flip=True,
            reverse=True,
        )
        commands = compile_ir(
            ModelIR(root=root, parameters=()),
            "ContourSheet",
        )["commands"]
        flange = commands[-1]["params"]
        self.assertEqual(flange["type"], "contour")
        self.assertEqual(flange["sketch"], "Contour")
        self.assertEqual(flange["curves"], "$contour_curves_2")
        self.assertEqual(flange["distance"], 30)
        self.assertTrue(flange["flip"])
        self.assertTrue(flange["reverse"])

    def test_connected_chain_blank_reuses_native_connected_sketch(self):
        blank = SketchChainIR(
            name="MixedBlank",
            plane=PlaneIR("XY"),
            segments=(
                SketchChainSegmentIR("line", (0, 0), (40, 0)),
                SketchChainSegmentIR(
                    "arc_three_point",
                    (40, 0),
                    (40, 20),
                    through=(50, 10),
                ),
                SketchChainSegmentIR("line", (40, 20), (0, 20)),
                SketchChainSegmentIR("line", (0, 20), (0, 0)),
            ),
            closed=True,
        )
        root = SheetBaseIR(
            blank=blank,
            rule=SheetRuleIR("Mixed Sheet", 2, 2, 0.5),
        )
        commands = compile_ir(
            ModelIR(root=root, parameters=()),
            "MixedSheet",
        )["commands"]
        geometry = [
            row for row in commands
            if row["command"] in {
                "sketch.line",
                "sketch.arc.three_point",
            }
        ]
        self.assertEqual(
            [row["command"] for row in geometry],
            [
                "sketch.line",
                "sketch.arc.three_point",
                "sketch.line",
                "sketch.line",
            ],
        )
        self.assertTrue(all(row["params"]["connect"] for row in geometry))



    def test_sheet_continuation_backend_rejects_non_sheet_base_even_if_ir_validation_is_bypassed(self):
        ordinary = PlacementIR(
            primitive=BoxIR(80, 40, 2),
            point=(0, 0, 0),
            anchor=(0, 0, -1),
            explicit=False,
        )
        for node_type in (
            SheetFoldIR,
            SheetEdgeFlangeIR,
            SheetHemIR,
            SheetPathFlangeIR,
            SheetPerforateIR,
        ):
            with self.subTest(node=node_type.__name__):
                malformed = object.__new__(node_type)
                object.__setattr__(malformed, "base", ordinary)
                with self.assertRaisesRegex(
                    ModelError,
                    "existing semantic sheet material",
                ):
                    compile_ir(
                        ModelIR(root=malformed, parameters=()),
                        "MalformedSheet",
                    )

if __name__ == "__main__":
    unittest.main()
