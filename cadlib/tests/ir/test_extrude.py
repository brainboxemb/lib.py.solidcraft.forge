"""OO Sketch.extrude authoring -> semantic IR contracts."""
import unittest

from scpf import (
    Box,
    Circle2D,
    Cylinder,
    Parameter,
    Polygon2D,
    Rectangle2D,
    RoundedRectangle2D,
    Sketch,
    SlotArcCenter2D,
    SlotArcThreePoint2D,
    SlotCenterPoint2D,
    SlotCenterToCenter2D,
    SlotOverall2D,
)
from scpf.ir import (
    BooleanIR,
    CircleProfileIR,
    ExtrudeIR,
    PlacementIR,
    PlaneIR,
    RegionIR,
    SketchIR,
    SketchRelationsIR,
    normalize_shape,
)


class ExtrudeAuthoringIRTests(unittest.TestCase):
    def test_circle_extrude_is_sketch_region_and_extent_ir(self):
        diameter = Parameter("diameter", 20)
        height = Parameter("height", 30)
        with Sketch(name="Profile", plane="XY") as sketch:
            Circle2D(d=diameter)

        model = normalize_shape(sketch.extrude(-height))
        self.assertIsInstance(model.root, ExtrudeIR)
        self.assertIsInstance(model.root.sketch, SketchIR)
        self.assertEqual(
            model.root.sketch.plane,
            PlaneIR(orientation="XY", origin=(0, 0, 0)),
        )
        self.assertIsInstance(model.root.sketch.profiles[0], CircleProfileIR)
        self.assertIs(model.root.sketch.profiles[0].diameter, diameter)
        self.assertEqual(model.root.regions, (RegionIR(outer=0),))
        self.assertEqual(model.root.direction, "negative")
        self.assertEqual(
            {parameter.name for parameter in model.parameters},
            {"diameter", "height"},
        )

    def test_rectangle_extrude_direction_is_semantic(self):
        for distance, sym, expected in ((5, False, "positive"), (-5, False, "negative"), (5, True, "symmetric")):
            with self.subTest(direction=expected):
                with Sketch(name="Profile", plane="XY") as sketch:
                    Rectangle2D(20, 12)
                model = normalize_shape(sketch.extrude(distance, sym=sym))
                self.assertIsInstance(model.root, ExtrudeIR)
                self.assertEqual(model.root.direction, expected)



    def test_closed_profile_family_supports_all_extrude_directions(self):
        factories = (
            lambda: Circle2D(d=10),
            lambda: Polygon2D(
                [(-8, -5), (8, -5), (8, 5), (-8, 5)],
                plane="XY",
            ),
            lambda: Rectangle2D(20, 12),
            lambda: RoundedRectangle2D(20, 12, 2),
            lambda: SlotCenterToCenter2D((-8, 0), (8, 0), 4),
            lambda: SlotOverall2D((-10, 0), (10, 0), 4),
            lambda: SlotCenterPoint2D((0, 0), (8, 0), 4),
            lambda: SlotArcThreePoint2D((-8, 0), (0, 6), (8, 0), 4),
            lambda: SlotArcCenter2D((0, 0), (8, 0), 4, sweep=120),
        )
        for index, factory in enumerate(factories, start=1):
            for distance, symmetric, direction in (
                (5, False, "positive"),
                (-5, False, "negative"),
                (5, True, "symmetric"),
            ):
                with self.subTest(profile=index, direction=direction):
                    with Sketch(name=f"Profile{index}", plane="XY") as sketch:
                        factory()
                    root = normalize_shape(
                        sketch.extrude(distance, sym=symmetric)
                    ).root
                    self.assertIsInstance(root, ExtrudeIR)
                    self.assertEqual(root.direction, direction)

    def test_extrude_composes_as_boolean_target_and_tool(self):
        with Sketch(name="BooleanBase", plane="XY") as base_profile:
            Rectangle2D(30, 20)
        target_root = normalize_shape(
            base_profile.extrude(8) - Cylinder(d=6, h=20)
        ).root
        self.assertIsInstance(target_root, BooleanIR)
        self.assertIsInstance(target_root.target, ExtrudeIR)
        self.assertIsInstance(target_root.tool, PlacementIR)

        with Sketch(name="JoinProfile", plane="XY") as tool_profile:
            Circle2D(d=12)
        tool_root = normalize_shape(
            Box(40, 30, 10) + tool_profile.extrude(14)
        ).root
        self.assertIsInstance(tool_root, BooleanIR)
        self.assertIsInstance(tool_root.target, PlacementIR)
        self.assertIsInstance(tool_root.tool, ExtrudeIR)

    def test_annular_and_concave_regions_are_semantic(self):
        outer = Parameter("outer_diameter", 10)
        inner = Parameter("inner_diameter", 8)
        length = Parameter("length", 30)
        with Sketch(name="Tube profile", plane="XY") as sketch:
            Circle2D(d=outer)
            Circle2D(d=inner)
        model = normalize_shape(
            sketch.extrude(
                length,
                profiles=[(4.5, 0)],
                exact_regions=True,
            )
        )
        self.assertEqual(
            model.root.regions,
            (RegionIR(outer=0, holes=(1,)),),
        )
        self.assertEqual(
            [parameter.name for parameter in model.parameters],
            ["outer_diameter", "inner_diameter", "length"],
        )

        with Sketch(name="Concave", plane="XY") as concave:
            Polygon2D(
                [(0, 0), (20, 0), (5, 10), (20, 30), (0, 30)],
                plane="XY",
            )
        concave_root = normalize_shape(
            concave.extrude(10, sym=True)
        ).root
        self.assertIsInstance(concave_root, ExtrudeIR)
        self.assertEqual(concave_root.regions, (RegionIR(outer=0),))

    def test_parameterized_polygon_extrude_reuses_sketch_relations(self):
        width = Parameter("polygon_width", 20)
        with Sketch(name="Parameterized", plane="XY") as sketch:
            Polygon2D(
                [(0, 0), (0, 30), (width, 30), (width, 0)],
                plane="XY",
            )
        root = normalize_shape(sketch.extrude(10, sym=True)).root
        relations = root.sketch.relations
        self.assertIsInstance(relations, SketchRelationsIR)
        self.assertEqual(
            [constraint.orientation for constraint in relations.constraints],
            ["vertical", "horizontal", "vertical", "horizontal"],
        )
        self.assertEqual(
            [dimension.line for dimension in relations.dimensions],
            [0, 1],
        )
        self.assertEqual(relations.dimensions[0].value, 30)
        self.assertIs(relations.dimensions[1].value, width)

if __name__ == "__main__":
    unittest.main()
