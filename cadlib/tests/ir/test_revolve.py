"""OO Sketch.revolve authoring -> semantic IR contracts."""
import unittest

from scpf import (
    Axis,
    AxisLine,
    Box,
    Circle2D,
    Parameter,
    Polygon2D,
    Rectangle2D,
    RoundedRectangle2D,
    Sketch,
    SlotCenterToCenter2D,
)
from scpf.core import Text2D
from scpf.ir import (
    AxisLineIR,
    BooleanIR,
    CircleProfileIR,
    PlaneIR,
    PolygonProfileIR,
    RectangleProfileIR,
    RegionIR,
    RevolveIR,
    RoundedRectangleProfileIR,
    SketchChainIR,
    SketchRelationsIR,
    normalize_shape,
)


class RevolveAuthoringIRTests(unittest.TestCase):
    def test_parameterized_polygon_revolve_keeps_axis_and_dependencies(self):
        radius = Parameter("radius", 4)
        length = Parameter("length", 10)
        sweep = Parameter("sweep", 270)
        with Sketch(name="Radial", plane="XZ") as sketch:
            Polygon2D(
                [(0, 0), (0, radius), (length, radius), (length, 0)],
                plane="XZ",
            )

        model = normalize_shape(sketch.revolve(axis=Axis.X, angle=sweep))
        self.assertIsInstance(model.root, RevolveIR)
        self.assertEqual(
            model.root.axis,
            AxisLineIR(direction="X", origin=(0, 0, 0)),
        )
        self.assertIsInstance(model.root.sketch.profiles[0], PolygonProfileIR)
        self.assertEqual(model.root.region, RegionIR(outer=0))
        self.assertEqual(
            {parameter.name for parameter in model.parameters},
            {"radius", "length", "sweep"},
        )



    def test_direct_profile_family_and_connected_graph_are_semantic(self):
        cases = (
            (lambda: Circle2D(d=8), CircleProfileIR),
            (lambda: Rectangle2D(8, 4), RectangleProfileIR),
            (lambda: RoundedRectangle2D(10, 6, 1), RoundedRectangleProfileIR),
            (
                lambda: Polygon2D(
                    [(0, 0), (0, 4), (8, 4), (8, 0)],
                    plane="XZ",
                ),
                PolygonProfileIR,
            ),
        )
        for index, (factory, expected) in enumerate(cases, start=1):
            with self.subTest(profile=expected.__name__):
                with Sketch(name=f"Profile{index}", plane="XZ") as sketch:
                    factory()
                root = normalize_shape(
                    sketch.revolve(axis=Axis.X, angle=180)
                ).root
                self.assertIsInstance(root, RevolveIR)
                self.assertIsInstance(root.sketch.profiles[0], expected)
                self.assertEqual(root.region, RegionIR(outer=0))

        with Sketch(name="ConnectedRevolve", plane="XZ") as sketch:
            profile = sketch.profile(start=(2, 0))
            profile.line_to((2, 6))
            profile.arc_through_to((8, 0), through=(8, 6))
            profile.line_to((2, 0))
            profile.close()
        connected = normalize_shape(
            sketch.revolve(axis=Axis.X, angle=120)
        ).root
        self.assertIsInstance(connected, RevolveIR)
        self.assertIsNone(connected.region)
        self.assertIsInstance(
            connected.sketch.graph.entities[0],
            SketchChainIR,
        )

    def test_revolve_direction_angle_and_boolean_composition_are_semantic(self):
        with Sketch(name="SymmetricRevolve", plane="XZ") as sketch:
            Polygon2D(
                [(0, 0), (0, 4), (8, 4), (8, 0)],
                plane="XZ",
            )
        symmetric = normalize_shape(
            sketch.revolve(axis=Axis.X, angle=140, sym=True)
        ).root
        self.assertEqual(symmetric.direction, "symmetric")
        self.assertEqual(symmetric.angle, 140)

        sweep = Parameter("sweep", 30)
        radius = Parameter("radius", 4)
        with Sketch(name="SymbolicRevolve", plane="XZ") as symbolic:
            Rectangle2D(radius * 2, 5)
        model = normalize_shape(
            symbolic.revolve(
                axis=Axis.X,
                angle=(sweep ** 2) / 30,
            )
        )
        self.assertIsInstance(model.root, RevolveIR)
        self.assertIsNotNone(model.root.angle.scalar_ir)
        self.assertEqual(
            {parameter.name for parameter in model.parameters},
            {"sweep", "radius"},
        )

        with Sketch(name="JoinRevolve", plane="XZ") as tool_profile:
            Polygon2D(
                [(0, 0), (0, 4), (8, 4), (8, 0)],
                plane="XZ",
            )
        boolean = normalize_shape(
            Box(40, 30, 10)
            | tool_profile.revolve(axis=Axis.X, angle=180)
        ).root
        self.assertIsInstance(boolean, BooleanIR)
        self.assertEqual(boolean.operation, "join")
        self.assertIsInstance(boolean.tool, RevolveIR)

    def test_unsupported_revolve_sketch_forms_fail_closed(self):
        unsupported = []
        with Sketch(name="SlotRevolve", plane="XZ") as sketch:
            SlotCenterToCenter2D((2, 0), (10, 0), 4)
        unsupported.append(sketch.revolve(axis=Axis.X, angle=90))

        with Sketch(name="TextRevolve", plane="XZ") as sketch:
            Text2D("A", height=5)
        unsupported.append(sketch.revolve(axis=Axis.X, angle=90))

        with Sketch(name="PatternRevolve", plane="XZ") as sketch:
            source = Circle2D(d=4)
            sketch.rectangular_pattern(
                source,
                count=2,
                spacing=8,
                direction=Axis.X,
            )
        unsupported.append(sketch.revolve(axis=Axis.X, angle=90))

        for authored in unsupported:
            with self.subTest(shape=type(authored).__name__):
                with self.assertRaisesRegex(
                    ValueError,
                    "requires one unpatterned supported",
                ):
                    normalize_shape(authored)

    def test_non_rectangular_parameterized_revolve_uses_coordinate_relations(self):
        width = Parameter("width", 10)
        height = Parameter("height", 4)
        half_width = width / 2
        crown = height + 1
        with Sketch(name="NonRectangle", plane="XZ") as sketch:
            Polygon2D(
                [
                    (0, 0),
                    (0, height),
                    (half_width, crown),
                    (width, 0),
                ],
                plane="XZ",
            )
        root = normalize_shape(sketch.revolve(axis=Axis.X)).root
        relations = root.sketch.relations
        self.assertIsInstance(relations, SketchRelationsIR)
        self.assertEqual(relations.constraints, ())
        self.assertEqual(relations.dimensions, ())
        self.assertEqual(
            [(dimension.point, dimension.axis) for dimension in relations.coordinate_dimensions],
            [
                (0, "x"), (0, "y"),
                (1, "x"), (1, "y"),
                (2, "x"), (2, "y"),
                (3, "x"), (3, "y"),
            ],
        )
        self.assertIs(relations.coordinate_dimensions[3].value, height)
        self.assertIs(relations.coordinate_dimensions[4].value, half_width)
        self.assertIs(relations.coordinate_dimensions[5].value, crown)
        self.assertIs(relations.coordinate_dimensions[6].value, width)

    def test_shifted_axis_and_plane_revolve_cut_is_one_semantic_feature(self):
        axis_x = Parameter("axis_x", 8)
        axis_z = Parameter("axis_z", 3)
        panel = Box(80, 46, 30)
        with Sketch(
            name="ShiftedPassThrough",
            plane="XY",
            offset=axis_z,
        ) as profile:
            Polygon2D(
                [(12, -5), (16, -5), (16, 5), (12, 5)],
                plane="XY",
            )
        root = normalize_shape(
            panel - profile.revolve(
                axis=AxisLine(
                    Axis.Y,
                    origin=(axis_x, 0, axis_z),
                ),
            )
        ).root
        self.assertIsInstance(root, RevolveIR)
        self.assertEqual(root.operation, "cut")
        self.assertEqual(
            root.axis,
            AxisLineIR("Y", origin=(axis_x, 0, axis_z)),
        )
        self.assertEqual(
            root.sketch.plane,
            PlaneIR("XY", origin=(0, 0, axis_z)),
        )

    def test_concave_and_mixed_role_revolve_remain_typed(self):
        with Sketch(name="ConcaveRevolve", plane="XZ") as sketch:
            Polygon2D(
                [(0, 0), (0, 5), (5, 2), (10, 5), (10, 0)],
                plane="XZ",
            )
        self.assertIsInstance(
            normalize_shape(sketch.revolve(axis=Axis.X)).root,
            RevolveIR,
        )

        shared = Parameter("shared", 4)
        with Sketch(name="MixedRole", plane="XZ") as sketch:
            Polygon2D(
                [(0, 0), (0, shared), (10, shared), (10, 0)],
                plane="XZ",
            )
        model = normalize_shape(
            sketch.revolve(axis=Axis.X, angle=shared)
        )
        self.assertEqual(
            [(parameter.name, parameter.roles) for parameter in model.parameters],
            [("shared", ("length", "angle"))],
        )

if __name__ == "__main__":
    unittest.main()
