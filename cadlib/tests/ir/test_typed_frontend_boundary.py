"""Typed frontend objects are the OO -> IR source of truth.

These tests deliberately corrupt the legacy kind/data compatibility snapshot on
typed authoring objects. Semantic normalization and parameter-role discovery
must continue from the object's class and named state.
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


def poison_compatibility_snapshot(*values):
    for value in values:
        object.__setattr__(value, "kind", "__legacy_snapshot_must_not_drive_ir__")
        object.__setattr__(value, "data", ("unusable",))


class TypedFrontendBoundaryTests(unittest.TestCase):
    def test_boolean_and_placement_ignore_kind_and_data_snapshot(self):
        thickness = Parameter("thickness", 12)
        bore = Parameter("bore", 8)
        x = Parameter("x", 10)

        tool = Cylinder(d=bore, h=30).at(x, 0, 0)
        design = Box(60, 40, thickness, anchor=Anchor.BOTTOM) - tool
        poison_compatibility_snapshot(tool, design)

        model = normalize_shape(design)
        self.assertIsInstance(model.root, BooleanIR)
        self.assertEqual(model.root.operation, "cut")
        self.assertEqual(
            [parameter.name for parameter in model.parameters],
            ["thickness", "bore", "x"],
        )

    def test_modifier_and_translation_ignore_compatibility_snapshot(self):
        length = Parameter("length", 50)
        radius = Parameter("radius", 2)
        translated = Box(length, 40, 20, anchor=Anchor.BOTTOM).move(5, 0, 0)
        design = translated.fillet(radius, edges=Edges.VERTICAL)
        poison_compatibility_snapshot(translated, design)

        model = normalize_shape(design)
        self.assertIsInstance(model.root, FilletIR)
        roles = {parameter.name: parameter.roles for parameter in model.parameters}
        self.assertEqual(roles["length"], ("length",))
        self.assertEqual(roles["radius"], ("length",))

    def test_feature_placement_and_hole_ignore_compatibility_snapshot(self):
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
        poison_compatibility_snapshot(hole, placed, design)

        model = normalize_shape(design)
        self.assertIsInstance(model.root, HoleIR)
        self.assertEqual(
            {parameter.name for parameter in model.parameters},
            {"hole_x", "hole_d"},
        )

    def test_sketch_profile_and_extrude_ignore_compatibility_snapshot(self):
        width = Parameter("width", 40)
        depth = Parameter("depth", 20)
        with Sketch(name="Profile", plane="XY") as sketch:
            profile = Rectangle2D(width, depth)
        design = sketch.extrude(8, sym=True)
        poison_compatibility_snapshot(profile, design)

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
        poison_compatibility_snapshot(cut, design)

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
        poison_compatibility_snapshot(profile, sheet, design)

        model = normalize_shape(design)
        self.assertIsInstance(model.root, SheetFoldIR)
        roles = {parameter.name: parameter.roles for parameter in model.parameters}
        self.assertEqual(roles["sheet_thickness"], ("length",))
        self.assertEqual(roles["sheet_radius"], ("length",))
        self.assertEqual(roles["sheet_angle"], ("angle",))


if __name__ == "__main__":
    unittest.main()
