"""OO modifier authoring -> semantic IR contracts."""
import unittest

from scpf import (
    Anchor,
    Axis,
    Box,
    Cone,
    Cylinder,
    Edges,
    Faces,
    FRONT,
    LEFT,
    Parameter,
    OvalTube,
    Polygon2D,
    RectTube,
    Sketch,
    Tube,
)
from scpf.ir import (
    BooleanIR,
    BoxIR,
    ChamferIR,
    CylinderIR,
    DirectionPairEdgeSetIR,
    EllipseProfileIR,
    ExtrudeIR,
    ExplicitEdgePicksIR,
    FaceBoundaryIR,
    FilletIR,
    ParallelEdgeSetIR,
    ShellIR,
    PlacementIR,
    ProfileEdgeSetIR,
    SolidTransformIR,
    normalize_shape,
)


class ModifierAuthoringIRTests(unittest.TestCase):
    def test_hollow_constructors_normalize_through_existing_shell_ir(self):
        diameter = Parameter("tube_d", 30)
        wall = Parameter("wall", 3)
        tube = normalize_shape(
            Tube(d=diameter, wall=wall, h=50, axis=Axis.X)
        )
        self.assertIsInstance(tube.root, ShellIR)
        self.assertIsInstance(tube.root.base, PlacementIR)
        self.assertIsInstance(tube.root.base.primitive, CylinderIR)
        self.assertIs(tube.root.base.primitive.diameter, diameter)
        self.assertIs(tube.root.thickness, wall)
        self.assertEqual(tube.root.open_faces.faces, ("left", "right"))

        rectangular = normalize_shape(RectTube(40, 20, wall, 100))
        self.assertIsInstance(rectangular.root, ShellIR)
        self.assertIsInstance(rectangular.root.base, PlacementIR)
        self.assertIsInstance(rectangular.root.base.primitive, BoxIR)
        self.assertIs(rectangular.root.thickness, wall)
        self.assertEqual(
            rectangular.root.open_faces.faces,
            ("bottom", "top"),
        )

        roles = {parameter.name: parameter.roles for parameter in tube.parameters}
        self.assertEqual(roles["tube_d"], ("length",))
        self.assertEqual(roles["wall"], ("length",))

    def test_oval_tube_normalizes_as_ellipse_extrude_then_shell(self):
        width = Parameter("oval_width", 50)
        depth = Parameter("oval_depth", 30)
        wall = Parameter("oval_wall", 3)
        height = Parameter("oval_height", 60)
        model = normalize_shape(
            OvalTube(
                width,
                depth,
                wall,
                height,
                anchor=Anchor.BOTTOM,
            )
        )
        self.assertIsInstance(model.root, ShellIR)
        self.assertIs(model.root.thickness, wall)
        self.assertEqual(model.root.open_faces.faces, ("bottom", "top"))
        self.assertIsInstance(model.root.base, ExtrudeIR)
        profile = model.root.base.sketch.profiles[0]
        self.assertIsInstance(profile, EllipseProfileIR)
        self.assertIs(profile.width, width)
        self.assertIs(profile.depth, depth)
        self.assertIs(model.root.base.distance, height)
        plane_z = model.root.base.sketch.plane.origin[2]
        self.assertEqual(plane_z.value, 0)
        self.assertEqual(
            [parameter.name for parameter in plane_z.parameters],
            ["oval_height"],
        )

        roles = {parameter.name: parameter.roles for parameter in model.parameters}
        for name in ("oval_width", "oval_depth", "oval_wall", "oval_height"):
            self.assertEqual(roles[name], ("length",))

    def test_vertical_fillet_keeps_selector_and_parameter_semantics(self):
        radius = Parameter("radius", 2)
        model = normalize_shape(
            Box(50, 40, 20, anchor=Anchor.BOTTOM).fillet(
                radius,
                edges=Edges.VERTICAL,
            )
        )
        self.assertIsInstance(model.root, FilletIR)
        self.assertIsInstance(model.root.base, PlacementIR)
        self.assertIs(model.root.radius, radius)
        self.assertEqual(model.root.edges, ParallelEdgeSetIR("Z"))

    def test_vertical_chamfer_keeps_same_semantic_edge_selector(self):
        model = normalize_shape(
            Box(50, 40, 20, anchor=Anchor.BOTTOM).chamfer(
                1.5,
                edges=Edges.VERTICAL,
            )
        )
        self.assertIsInstance(model.root, ChamferIR)
        self.assertEqual(model.root.edges, ParallelEdgeSetIR("Z"))


    def test_rigid_transform_is_one_semantic_history_feature(self):
        offset = Parameter("offset", 30)
        angle = Parameter("angle", 25)
        model = normalize_shape(
            Box(40, 12, 10).transform(
                translate=(offset, 20, 5),
                axis=Axis.Z,
                angle=angle,
                origin=(0, 0, 0),
            )
        )
        self.assertIsInstance(model.root, SolidTransformIR)
        self.assertIsInstance(model.root.base, PlacementIR)
        self.assertEqual(model.root.translation, (offset, 20, 5))
        self.assertEqual(model.root.axis, (0.0, 0.0, 1.0))
        roles = {parameter.name: parameter.roles for parameter in model.parameters}
        self.assertEqual(roles["offset"], ("length",))
        self.assertEqual(roles["angle"], ("angle",))



    def test_selector_family_is_semantic(self):
        cases = (
            (
                Box(80, 50, 8, anchor=Anchor.BOTTOM).chamfer(
                    2,
                    edges=FRONT + LEFT,
                ),
                ChamferIR,
                DirectionPairEdgeSetIR(((-1, -1, 0),)),
            ),
            (
                Box(80, 50, 8, anchor=Anchor.BOTTOM).fillet(
                    2,
                    edges=[(-40, -25, 0)],
                ),
                FilletIR,
                ExplicitEdgePicksIR(((-40, -25, 0),)),
            ),
            (
                Box(80, 50, 8, anchor=Anchor.BOTTOM).chamfer(
                    1,
                    edges=Edges.from_faces(Faces.TOP, Faces.FRONT),
                ),
                ChamferIR,
                FaceBoundaryIR(("top", "front")),
            ),
        )
        for authored, node_type, selector in cases:
            with self.subTest(selector=type(selector).__name__):
                root = normalize_shape(authored).root
                self.assertIsInstance(root, node_type)
                self.assertEqual(root.edges, selector)

    def test_named_profile_selectors_and_history_are_semantic(self):
        with Sketch(name="ProfileEdges", plane="XZ") as sketch:
            Polygon2D(
                [
                    ("start", (0, 0)),
                    ("tip", (10, 0)),
                    ("far", (10, 8)),
                    ("end", (0, 8)),
                ],
                plane="XZ",
                world=True,
            )
        body = sketch.extrude(8, sym=True)

        segment = normalize_shape(
            body.chamfer(0.5, edges=Edges.from_profile("start"))
        ).root
        self.assertEqual(
            segment.edges,
            ProfileEdgeSetIR(("start",), "segments", "both"),
        )

        vertex = normalize_shape(
            body.fillet(
                0.5,
                edges=Edges.from_vertices("tip", "end"),
            )
        ).root
        self.assertEqual(
            vertex.edges,
            ProfileEdgeSetIR(("tip", "end"), "vertices", "axis"),
        )

        history = normalize_shape(
            body.fillet(
                0.5,
                edges=Edges.from_vertices("tip"),
            ).chamfer(
                0.25,
                edges=Edges.from_profile("far"),
            )
        ).root
        self.assertIsInstance(history, ChamferIR)
        self.assertIsInstance(history.base, FilletIR)
        self.assertEqual(
            history.edges,
            ProfileEdgeSetIR(("far",), "segments", "both"),
        )

    def test_face_boundary_and_asymmetric_chamfer_keep_semantic_state(self):
        primary = Parameter("primary_chamfer", 0.18)
        secondary = Parameter("secondary_chamfer", 0.65)
        model = normalize_shape(
            Box(60, 40, 12, anchor=Anchor.BOTTOM).chamfer(
                primary,
                distance2=secondary,
                flip=True,
                edges=Edges.from_faces(Faces.TOP),
            )
        )
        self.assertIsInstance(model.root, ChamferIR)
        self.assertIs(model.root.distance, primary)
        self.assertIs(model.root.distance2, secondary)
        self.assertTrue(model.root.flip)
        self.assertEqual(
            model.root.edges,
            FaceBoundaryIR(("top",)),
        )
        roles = {parameter.name: parameter.roles for parameter in model.parameters}
        self.assertEqual(roles["primary_chamfer"], ("length",))
        self.assertEqual(roles["secondary_chamfer"], ("length",))

        cylinder = normalize_shape(
            Cylinder(d=30, h=12, anchor=Anchor.BOTTOM).fillet(
                2,
                edges=Edges.from_faces(Faces.TOP),
            )
        ).root
        self.assertIsInstance(cylinder, FilletIR)
        self.assertEqual(cylinder.edges, FaceBoundaryIR(("top",)))

    def test_fillet_then_cone_join_preserves_semantic_feature_order(self):
        filleted = Box(
            50,
            40,
            20,
            anchor=Anchor.BOTTOM,
        ).fillet(2, edges=Edges.VERTICAL)
        cone = Cone(
            d=18,
            top_d=10,
            h=8,
            anchor=Anchor.BOTTOM,
        ).at(0, 0, 18, anchor=Anchor.BOTTOM)
        root = normalize_shape(filleted + cone).root
        self.assertIsInstance(root, BooleanIR)
        self.assertEqual(root.operation, "join")
        self.assertIsInstance(root.target, FilletIR)
        self.assertIsInstance(root.tool, PlacementIR)

if __name__ == "__main__":
    unittest.main()
