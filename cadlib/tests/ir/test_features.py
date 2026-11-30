"""OO feature authoring -> semantic IR contracts."""
import unittest

from scpf import (
    Anchor,
    Axis,
    AxisLine,
    Boss,
    Box,
    Sketch,
    Circle2D,
    CounterboreHole,
    CountersinkHole,
    Cylinder,
    Depth,
    Edges,
    Faces,
    Hole,
    Lip,
    Parameter,
    Rest,
    SnapFit,
    ThreadedHole,
    X,
    Y,
)
from scpf.ir import (
    AnchoredCylinderIR,
    AxisLineIR,
    BodyIR,
    BossFeatureIR,
    BoundOffsetIR,
    ChamferIR,
    CircularPatternIR,
    CylinderIR,
    FeaturePlacementIR,
    FeatureRefIR,
    ExtrudeIR,
    HoleIR,
    LipFeatureIR,
    ParameterIR,
    PlacementIR,
    PlasticFeatureIR,
    RectangularPatternIR,
    RestFeatureIR,
    ShellIR,
    SnapFitFeatureIR,
    normalize_shape,
    resolve_feature_ref,
)


class FeatureAuthoringIRTests(unittest.TestCase):
    def test_anchored_cylinder_join_is_semantic_body_history(self):
        plate = Box(80, 50, 8, anchor=Anchor.BOTTOM)
        boss = Cylinder(d=24, h=14).attach(
            plate,
            parent=Anchor.TOP,
            child=Anchor.BOTTOM,
        )
        root = normalize_shape(plate + boss).root

        self.assertIsInstance(root, AnchoredCylinderIR)
        self.assertIsInstance(root.target, PlacementIR)
        self.assertIsInstance(root.cylinder, CylinderIR)
        self.assertEqual(root.operation, "join")
        self.assertEqual(root.placement.parent_anchor, "top")
        self.assertEqual(root.placement.child_anchor, "bottom")

    def test_anchored_hole_is_typed_feature_history(self):
        x = Parameter("hole_x", 7)
        diameter = Parameter("bore_d", 6)
        plate = Box(60, 40, 10, anchor=Anchor.BOTTOM)
        hole = Hole(d=diameter, depth=Depth.THROUGH_ALL).attach(
            plate,
            parent=Anchor.TOP,
            child=Anchor.BOTTOM,
            offset=(x, 0),
        )

        model = normalize_shape(plate + hole)
        self.assertIsInstance(model.root, HoleIR)
        self.assertIsInstance(model.root.target, PlacementIR)
        self.assertIsInstance(model.root.placement, FeaturePlacementIR)
        self.assertEqual(model.root.placement.mode, "anchored")
        self.assertEqual(model.root.placement.parent_anchor, "top")
        self.assertEqual(model.root.placement.child_anchor, "bottom")
        self.assertEqual(model.root.placement.offset, (x, 0))
        self.assertEqual(
            {parameter.name for parameter in model.parameters},
            {"hole_x", "bore_d"},
        )



    def test_plastic_feature_family_is_typed_history(self):
        size = Parameter("plastic_size", 4)
        body = Box(100, 60, 12, anchor=Anchor.BOTTOM)
        features = (
            Lip(width=size, height=3).at(-30, 0, 12),
            SnapFit(
                length=20,
                thickness=2,
                width=8,
                catch_depth=1.5,
                catch_length=4,
                hook=(1, 0, 0),
                direction=(0, 0, 1),
            ).at(-10, 0, 12),
            Boss(
                d=10,
                h=8,
                hole_d=3,
                direction=(0, 0, 1),
            ).at(10, 0, 12),
            Rest(
                width=12,
                height=size,
                length=24,
                along=(1, 0, 0),
                direction=(0, 0, 1),
            ).at(30, 0, 12),
        )
        for authored in features:
            body = body + authored

        model = normalize_shape(body)
        nodes = []
        current = model.root
        while isinstance(current, PlasticFeatureIR):
            nodes.append(current)
            current = current.target
        nodes.reverse()
        self.assertEqual(
            [type(node.feature) for node in nodes],
            [
                LipFeatureIR,
                SnapFitFeatureIR,
                BossFeatureIR,
                RestFeatureIR,
            ],
        )
        self.assertTrue(
            all(node.placement.mode == "absolute" for node in nodes)
        )
        self.assertEqual(
            model.parameters,
            (ParameterIR("plastic_size", 4, roles=("length",)),),
        )

    def test_anchored_plastic_placement_preserves_bound_offsets(self):
        delta = Parameter("lip_delta", 2)
        wall = Parameter("wall", 2)
        shell = Box(
            80,
            50,
            30,
            anchor=Anchor.BOTTOM,
        ).shell(wall, open=Faces.TOP)
        lip = Lip(width=3, height=4).attach(
            shell,
            parent=Anchor.INNER_BOTTOM,
            child=Anchor.BOTTOM,
            offset=(X.MIN + 10 + delta, Y.MAX - 5),
        )
        root = normalize_shape(shell + lip).root
        self.assertIsInstance(root, PlasticFeatureIR)
        self.assertEqual(root.placement.mode, "anchored")
        self.assertEqual(root.placement.parent_anchor, "inner_bottom")
        self.assertIsInstance(root.placement.offset[0], BoundOffsetIR)
        self.assertIsInstance(root.placement.offset[1], BoundOffsetIR)
        self.assertIn("lip_delta", str(root.placement.offset[0].delta))

    def test_hole_family_preserves_semantics_and_parameter_roles(self):
        hole_d = Parameter("hole_d", 6)
        hole_depth = Parameter("hole_depth", 8)
        sink_angle = Parameter("sink_angle", 90)
        thread_depth = Parameter("thread_depth", 10)
        body = Box(120, 40, 12, anchor=Anchor.BOTTOM)
        features = (
            Hole(
                d=hole_d,
                depth=hole_depth,
                direction=(0, 0, -1),
            ).at(-45, 0, 12),
            CounterboreHole(
                d=6,
                counterbore_d=12,
                counterbore_depth=4,
                direction=(0, 0, -1),
            ).at(-15, 0, 12),
            CountersinkHole(
                d=6,
                countersink_d=12,
                countersink_angle=sink_angle,
                direction=(0, 0, -1),
            ).at(15, 0, 12),
            ThreadedHole(
                thread="M6",
                d=5,
                direction=(0, 0, -1),
                thread_depth=thread_depth,
                modeled=True,
                ease_out="short",
            ).at(45, 0, 12),
        )
        for authored in features:
            body = body + authored

        model = normalize_shape(body)
        holes = []
        current = model.root
        while isinstance(current, HoleIR):
            holes.append(current)
            current = current.target
        holes.reverse()
        self.assertEqual(
            [hole.hole_type for hole in holes],
            ["simple", "counterbore", "countersink", "threaded"],
        )
        self.assertIs(holes[0].diameter, hole_d)
        self.assertIs(holes[0].depth, hole_depth)
        self.assertIs(holes[2].countersink_angle, sink_angle)
        self.assertIs(holes[3].thread_depth, thread_depth)
        roles = {parameter.name: parameter.roles for parameter in model.parameters}
        self.assertEqual(roles["sink_angle"], ("angle",))
        self.assertEqual(roles["hole_d"], ("length",))

        auto = normalize_shape(
            Box(40, 30, 10, anchor=Anchor.BOTTOM)
            + Hole(d=5).at(0, 0, 10)
        ).root
        self.assertIsInstance(auto, HoleIR)
        self.assertIsNone(auto.direction)
        self.assertEqual(auto.depth_mode, "through_all")

        cylinder_target = normalize_shape(
            Cylinder(d=30, h=12, anchor=Anchor.BOTTOM)
            + Hole(d=5, direction=(0, 0, -1)).at(0, 0, 12)
        ).root
        self.assertIsInstance(cylinder_target.target, BodyIR)

        direction_parameter = Parameter("drill_direction", -1)
        with self.assertRaisesRegex(
            ValueError,
            "Hole direction currently requires one fixed XYZ vector",
        ):
            normalize_shape(
                Box(30, 30, 12, anchor=Anchor.BOTTOM)
                + Hole(
                    d=5,
                    direction=(0, 0, direction_parameter),
                ).at(0, 0, 12)
            )

    def test_attached_extrude_cut_can_be_pattern_source(self):
        plate = Box(80, 50, 8, anchor=Anchor.BOTTOM)
        with Sketch(name="Hole", on=plate, parent=Anchor.TOP) as hole:
            Circle2D(d=8)
        source_cut = hole.extrude(Depth.THROUGH_ALL)
        cut = plate - source_cut

        patterned = normalize_shape(
            cut.rectangular_pattern(
                source_cut,
                count=2,
                spacing=30,
                direction=Axis.X,
            )
        ).root

        self.assertIsInstance(patterned, RectangularPatternIR)
        self.assertEqual(patterned.sources, (FeatureRefIR(("root",)),))
        resolved = resolve_feature_ref(patterned.base, patterned.sources[0])
        self.assertIsInstance(resolved, ExtrudeIR)
        self.assertEqual(resolved.operation, "cut")
        self.assertTrue(resolved.through_all)

    def test_feature_pattern_references_and_axes_are_semantic(self):
        bolts = Parameter("bolts", 6)
        pcd = Parameter("pcd", 60)
        plate = Box(100, 100, 6, anchor=Anchor.BOTTOM)
        source = Hole(
            d=8,
            direction=(0, 0, -1),
        ).at(pcd / 2, 0, 6)
        plate = plate + source

        circular = normalize_shape(
            plate.circular_pattern(
                source,
                count=bolts,
                axis=Axis.Z,
            )
        )
        self.assertIsInstance(circular.root, CircularPatternIR)
        self.assertEqual(
            circular.root.sources,
            (FeatureRefIR(("root",)),),
        )
        self.assertIs(
            resolve_feature_ref(
                circular.root.base,
                circular.root.sources[0],
            ),
            circular.root.base,
        )
        self.assertEqual(circular.root.axis, AxisLineIR("Z"))
        self.assertIs(circular.root.count, bolts)

        rectangular = normalize_shape(
            plate.rectangular_pattern(
                source,
                count=3,
                spacing=20,
                direction=Axis.X,
                count2=2,
                spacing2=15,
                direction2=Axis.Y,
            )
        ).root
        self.assertIsInstance(rectangular, RectangularPatternIR)
        self.assertEqual(rectangular.count1, 3)
        self.assertEqual(rectangular.count2, 2)

        axis_x = Parameter("pattern_axis_x", 5)
        axis_z = Parameter("pattern_axis_z", 7)
        custom = normalize_shape(
            plate.circular_pattern(
                source,
                count=4,
                axis=AxisLine(
                    (0, 1, 1),
                    origin=(axis_x, 0, axis_z),
                ),
                angle=180,
            )
        )
        self.assertEqual(custom.root.axis.direction, (0.0, 1.0, 1.0))
        self.assertIs(custom.root.axis.origin[0], axis_x)
        self.assertIs(custom.root.axis.origin[2], axis_z)

    def test_hole_and_shell_compose_over_generic_body_history(self):
        chamfered = Box(
            80,
            50,
            20,
            anchor=Anchor.BOTTOM,
        ).chamfer(
            1,
            edges=Edges.from_faces(Faces.TOP),
        )
        shelled = normalize_shape(
            chamfered.shell(2, open=Faces.FRONT)
        ).root
        self.assertIsInstance(shelled, ShellIR)
        self.assertIsInstance(shelled.base, ChamferIR)

        drilled = normalize_shape(
            chamfered
            + Hole(d=5, direction=(0, 0, -1)).at(0, 0, 20)
        ).root
        self.assertIsInstance(drilled, HoleIR)
        self.assertIsInstance(drilled.target, ChamferIR)

if __name__ == "__main__":
    unittest.main()
