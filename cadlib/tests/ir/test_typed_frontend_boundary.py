"""Typed frontend objects are the sole OO -> IR source of truth.

These tests require representative authoring objects to expose named state
without a parallel kind/data compatibility representation.
"""
import unittest

from scpf import (
    Anchor,
    Box,
    Cylinder,
    Edges,
    Hole,
    Parameter,
    Rectangle2D,
    Sketch,
)
from scpf.ir import (
    BooleanIR,
    ExtrudeIR,
    FilletIR,
    HoleIR,
    RectangularPatternIR,
    SheetFoldIR,
    normalize_shape,
)


def assert_no_tagged_snapshot(testcase, *values):
    for value in values:
        testcase.assertFalse(hasattr(value, "kind"))
        testcase.assertFalse(hasattr(value, "data"))


class TypedFrontendBoundaryTests(unittest.TestCase):
    def test_boolean_and_placement_use_named_typed_state(self):
        thickness = Parameter("thickness", 12)
        bore = Parameter("bore", 8)
        x = Parameter("x", 10)

        tool = Cylinder(d=bore, h=30).at(x, 0, 0)
        design = Box(60, 40, thickness, anchor=Anchor.BOTTOM) - tool
        assert_no_tagged_snapshot(self, tool, design)

        model = normalize_shape(design)
        self.assertIsInstance(model.root, BooleanIR)
        self.assertEqual(model.root.operation, "cut")
        self.assertEqual(
            [parameter.name for parameter in model.parameters],
            ["thickness", "bore", "x"],
        )

    def test_modifier_and_translation_use_named_typed_state(self):
        length = Parameter("length", 50)
        radius = Parameter("radius", 2)
        translated = Box(length, 40, 20, anchor=Anchor.BOTTOM).move(5, 0, 0)
        design = translated.fillet(radius, edges=Edges.VERTICAL)
        assert_no_tagged_snapshot(self, translated, design)

        model = normalize_shape(design)
        self.assertIsInstance(model.root, FilletIR)
        roles = {parameter.name: parameter.roles for parameter in model.parameters}
        self.assertEqual(roles["length"], ("length",))
        self.assertEqual(roles["radius"], ("length",))

    def test_feature_placement_and_hole_use_named_typed_state(self):
        offset = Parameter("hole_x", 7)
        diameter = Parameter("hole_d", 6)
        plate = Box(60, 40, 10, anchor=Anchor.BOTTOM)
        hole = Hole(d=diameter)
        placed = hole.attach(
            plate,
            parent=Anchor.TOP,
            child=Anchor.BOTTOM,
            offset=(offset, 0),
        )
        design = plate + placed
        assert_no_tagged_snapshot(self, hole, placed, design)

        model = normalize_shape(design)
        self.assertIsInstance(model.root, HoleIR)
        self.assertEqual(
            {parameter.name for parameter in model.parameters},
            {"hole_x", "hole_d"},
        )

    def test_sketch_profile_and_extrude_use_named_typed_state(self):
        width = Parameter("width", 40)
        depth = Parameter("depth", 20)
        with Sketch(name="Profile", plane="XY") as sketch:
            profile = Rectangle2D(width, depth)
        design = sketch.extrude(8, sym=True)
        assert_no_tagged_snapshot(self, profile, design)

        model = normalize_shape(design)
        self.assertIsInstance(model.root, ExtrudeIR)
        self.assertEqual(
            {parameter.name for parameter in model.parameters},
            {"width", "depth"},
        )

    def test_pattern_uses_typed_state_for_geometry_and_parameter_roles(self):
        count = Parameter("count", 3)
        spacing = Parameter("spacing", 15)
        hole = Hole(d=5).at(0, 0, 0)
        cut = Box(60, 40, 10, anchor=Anchor.BOTTOM) - hole
        design = cut.rectangular_pattern(
            hole,
            count=count,
            spacing=spacing,
        )
        assert_no_tagged_snapshot(self, cut, design)

        model = normalize_shape(design)
        self.assertIsInstance(model.root, RectangularPatternIR)
        roles = {parameter.name: parameter.roles for parameter in model.parameters}
        self.assertEqual(roles["count"], ("count",))
        self.assertEqual(roles["spacing"], ("length",))

    def test_sheet_history_uses_typed_state_for_parameter_roles(self):
        thickness = Parameter("sheet_thickness", 2)
        radius = Parameter("sheet_radius", 2)
        angle = Parameter("sheet_angle", 90)
        with Sketch(name="Blank", plane="XY") as sketch:
            profile = Rectangle2D(80, 40)
        sheet = sketch.sheet_metal(
            thickness=thickness,
            bend_radius=radius,
            rule_name="Typed Sheet",
        )
        design = sheet.fold(
            line=((20, -20), (20, 20)),
            angle=angle,
            fixed=(-30, 0, 0),
        )
        assert_no_tagged_snapshot(self, profile, sheet, design)

        model = normalize_shape(design)
        self.assertIsInstance(model.root, SheetFoldIR)
        roles = {parameter.name: parameter.roles for parameter in model.parameters}
        self.assertEqual(roles["sheet_thickness"], ("length",))
        self.assertEqual(roles["sheet_radius"], ("length",))
        self.assertEqual(roles["sheet_angle"], ("angle",))


if __name__ == "__main__":
    unittest.main()
