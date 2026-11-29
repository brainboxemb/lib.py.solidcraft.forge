"""Mitcad body-operation lowering starts at semantic IR."""
import unittest

from scpf.backends.mitcad import compile_ir
from scpf.compiler import ModelError
from scpf.core import Parameter
from scpf.ir import (
    BooleanIR,
    BoxIR,
    ChamferIR,
    CircleProfileIR,
    ConfigurationIR,
    ConfigurationRowIR,
    ConeIR,
    CylinderIR,
    DirectionPairEdgeSetIR,
    ExtrudeIR,
    FaceBoundaryIR,
    FeatureRefIR,
    FilletIR,
    ModelIR,
    ParallelEdgeSetIR,
    ParameterIR,
    ProfileEdgeSetIR,
    PlacementIR,
    PlaneIR,
    PolygonProfileIR,
    RectangleProfileIR,
    RoundedRectangleProfileIR,
    RegionIR,
    SketchIR,
    SketchSupportIR,
    SuppressionColumnIR,
)


def placement(primitive, point=(0, 0, 0), anchor=(0, 0, -1)):
    return PlacementIR(
        primitive=primitive,
        point=point,
        anchor=anchor,
        explicit=point != (0, 0, 0),
    )

def circle_extrude(
    diameter,
    distance,
    *,
    offset=0,
    rotation=None,
    center=(0, 0),
):
    return ExtrudeIR(
        sketch=SketchIR(
            name="Circle",
            plane=PlaneIR("XY", (0, 0, offset)),
            profiles=(CircleProfileIR(diameter, center=center),),
            rotation=rotation,
        ),
        regions=(RegionIR(outer=0),),
        distance=distance,
        direction="positive",
    )


def rectangle_extrude(width, depth, distance, *, direction="positive", center=(0, 0)):
    return ExtrudeIR(
        sketch=SketchIR(
            name="Rectangle",
            plane=PlaneIR("XY"),
            profiles=(RectangleProfileIR(width, depth, center=center),),
        ),
        regions=(RegionIR(outer=0),),
        distance=distance,
        direction=direction,
    )



def rectangle_target_attached_circle_through_all_cut(
    *,
    width=100,
    depth=60,
    thickness=10,
    spacing=40,
    target_direction="positive",
    target_plane=None,
    target_profile=None,
):
    plane = PlaneIR("XY") if target_plane is None else target_plane
    profile = (
        RectangleProfileIR(
            width,
            depth,
            center=(width / 2, depth / 2),
        )
        if target_profile is None
        else target_profile
    )
    base = ExtrudeIR(
        sketch=SketchIR(
            name="Base",
            plane=plane,
            profiles=(profile,),
        ),
        regions=(RegionIR(outer=0),),
        distance=thickness,
        direction=target_direction,
    )
    sketch = SketchIR(
        name="Hole",
        plane=PlaneIR("XY"),
        profiles=(
            CircleProfileIR(
                8,
                center=(width / 2, (depth - spacing) / 2),
            ),
        ),
        support=SketchSupportIR(target=base, parent="top"),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=None,
        direction="negative",
        operation="cut",
        target=base,
        through_all=True,
    )


def attached_circle_join(*, parent="top", direction="positive"):
    base = circle_extrude(100, 10)
    sketch = SketchIR(
        name="Hub",
        plane=PlaneIR("XY"),
        profiles=(CircleProfileIR(44),),
        support=SketchSupportIR(target=base, parent=parent),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=16,
        direction=direction,
        operation="join",
        target=base,
    )


def attached_circle_through_all_cut():
    base = circle_extrude(60, 12)
    sketch = SketchIR(
        name="Bore",
        plane=PlaneIR("XY"),
        profiles=(CircleProfileIR(10),),
        support=SketchSupportIR(target=base, parent="top"),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=None,
        direction="negative",
        operation="cut",
        target=base,
        through_all=True,
    )


def attached_circle_finite_cut():
    base = circle_extrude(60, 12)
    sketch = SketchIR(
        name="Blind bore",
        plane=PlaneIR("XY"),
        profiles=(CircleProfileIR(10),),
        support=SketchSupportIR(target=base, parent="top"),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=5,
        direction="negative",
        operation="cut",
        target=base,
    )


def box_attached_circle_through_all_cut(center=(0, 0)):
    base = placement(BoxIR(80, 50, 12))
    sketch = SketchIR(
        name="Bore",
        plane=PlaneIR("XY"),
        profiles=(CircleProfileIR(8, center=center),),
        support=SketchSupportIR(target=base, parent="top"),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=None,
        direction="negative",
        operation="cut",
        target=base,
        through_all=True,
    )


def box_attached_circle_join(
    *,
    center=(6, 4),
    diameter=12,
    distance=8,
):
    base = placement(BoxIR(80, 50, 12))
    sketch = SketchIR(
        name="Hub",
        plane=PlaneIR("XY"),
        profiles=(CircleProfileIR(diameter, center=center),),
        support=SketchSupportIR(target=base, parent="top"),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=distance,
        direction="positive",
        operation="join",
        target=base,
    )


def box_attached_rectangle_join(
    *,
    center=(12, -6),
    width=20,
    depth=10,
    distance=8,
):
    base = placement(BoxIR(80, 50, 12))
    sketch = SketchIR(
        name="Pad",
        plane=PlaneIR("XY"),
        profiles=(RectangleProfileIR(width, depth, center=center),),
        support=SketchSupportIR(target=base, parent="top"),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=distance,
        direction="positive",
        operation="join",
        target=base,
    )


def box_attached_circle_finite_cut(
    *,
    center=(6, 4),
    diameter=12,
    distance=5,
):
    base = placement(BoxIR(80, 50, 12))
    sketch = SketchIR(
        name="Pocket",
        plane=PlaneIR("XY"),
        profiles=(CircleProfileIR(diameter, center=center),),
        support=SketchSupportIR(target=base, parent="top"),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=distance,
        direction="negative",
        operation="cut",
        target=base,
    )


def box_attached_rectangle_finite_cut(
    *,
    center=(12, -6),
    width=20,
    depth=10,
    distance=5,
):
    base = placement(BoxIR(80, 50, 12))
    sketch = SketchIR(
        name="Pocket",
        plane=PlaneIR("XY"),
        profiles=(RectangleProfileIR(width, depth, center=center),),
        support=SketchSupportIR(target=base, parent="top"),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=distance,
        direction="negative",
        operation="cut",
        target=base,
    )


def box_attached_rectangle_through_all_cut(
    *,
    center=(12, -6),
    width=20,
    depth=10,
):
    base = placement(BoxIR(80, 50, 12))
    sketch = SketchIR(
        name="Window",
        plane=PlaneIR("XY"),
        profiles=(RectangleProfileIR(width, depth, center=center),),
        support=SketchSupportIR(target=base, parent="top"),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=None,
        direction="negative",
        operation="cut",
        target=base,
        through_all=True,
    )


def chamfered_box_attached_circle_through_all_cut(
    *,
    chamfer_edges=None,
):
    base = placement(BoxIR(100, 70, 10))
    chamfered = ChamferIR(
        base=base,
        distance=8,
        edges=(
            ParallelEdgeSetIR("Z")
            if chamfer_edges is None
            else chamfer_edges
        ),
    )
    sketch = SketchIR(
        name="Top hole",
        plane=PlaneIR("XY"),
        profiles=(CircleProfileIR(12),),
        support=SketchSupportIR(target=chamfered, parent="top"),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=None,
        direction="negative",
        operation="cut",
        target=chamfered,
        through_all=True,
    )


def filleted_box_attached_circle_through_all_cut(
    *,
    fillet_edges=None,
):
    base = placement(BoxIR(100, 70, 10))
    filleted = FilletIR(
        base=base,
        radius=8,
        edges=(
            ParallelEdgeSetIR("Z")
            if fillet_edges is None
            else fillet_edges
        ),
    )
    sketch = SketchIR(
        name="Top hole",
        plane=PlaneIR("XY"),
        profiles=(CircleProfileIR(12),),
        support=SketchSupportIR(target=filleted, parent="top"),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=None,
        direction="negative",
        operation="cut",
        target=filleted,
        through_all=True,
    )


def cylinder_attached_circle_through_all_cut():
    base = placement(CylinderIR(12, 60, "Z"))
    sketch = SketchIR(
        name="Unsupported bore",
        plane=PlaneIR("XY"),
        profiles=(CircleProfileIR(8),),
        support=SketchSupportIR(target=base, parent="top"),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=None,
        direction="negative",
        operation="cut",
        target=base,
        through_all=True,
    )


def box_attached_polygon_through_all_cut(points=(
    (-10, -8),
    (10, -8),
    (10, 8),
    (-10, 8),
)):
    base = placement(BoxIR(80, 60, 5))
    sketch = SketchIR(
        name="Through cut",
        plane=PlaneIR("XY"),
        profiles=(PolygonProfileIR(points=tuple(points)),),
        support=SketchSupportIR(target=base, parent="top"),
    )
    return ExtrudeIR(
        sketch=sketch,
        regions=(RegionIR(outer=0),),
        distance=None,
        direction="negative",
        operation="cut",
        target=base,
        through_all=True,
    )


class MitcadOperationLoweringTests(unittest.TestCase):
    def test_face_boundary_chamfer_uses_runtime_topology_binding(self):
        model = ModelIR(
            root=ChamferIR(
                base=PlacementIR(
                    primitive=BoxIR(60, 40, 12),
                    point=(0, 0, 0),
                    anchor=(0, 0, -1),
                    explicit=False,
                ),
                distance=2,
                edges=FaceBoundaryIR(("top",)),
            ),
            parameters=(),
        )

        document = compile_ir(model, "TopologyFaceBoundaryBox")
        self.assertEqual(
            [row["cmd"] for row in document["commands"]],
            ["add_feature"],
        )
        self.assertEqual(len(document["replay"]), 1)
        stage = document["replay"][0]
        self.assertEqual(stage["bind_single_body"], "body")
        self.assertEqual(
            stage["bind_face_boundary_edges"],
            {
                "name": "edges",
                "body": "body",
                "face": {
                    "surface": "plane",
                    "normal": [0, 0, 1],
                    "normal_tolerance": 1e-06,
                },
            },
        )
        definition = stage["commands"][0]["def"]
        self.assertEqual(definition["type"], "chamfer")
        self.assertEqual(definition["body"], {"$mitcad_bind": "body"})
        self.assertEqual(definition["edges"], {"$mitcad_bind": "edges"})
        self.assertEqual(
            definition["size"],
            {"type": "equal_distance", "distance": 2},
        )

    def test_cylinder_cut_keeps_symbolic_center_without_backend_ids(self):
        bore_x = Parameter("bore_x", 8)
        bore_y = Parameter("bore_y", -5)
        model = ModelIR(
            root=BooleanIR(
                "cut",
                PlacementIR(
                    primitive=BoxIR(60, 40, 12),
                    point=(0, 0, 0),
                    anchor=(0, 0, -1),
                    explicit=False,
                ),
                PlacementIR(
                    primitive=CylinderIR(
                        height=32,
                        diameter=10,
                        axis="Z",
                    ),
                    point=(bore_x, bore_y, 0),
                    anchor=(0, 0, 0),
                    explicit=True,
                ),
            ),
            parameters=(
                ParameterIR("bore_x", 8),
                ParameterIR("bore_y", -5),
            ),
        )

        features = [
            row["def"]
            for row in compile_ir(model, "CylinderSubtract")["commands"]
            if row["cmd"] == "add_feature"
        ]
        self.assertEqual(
            [feature["type"] for feature in features],
            ["box", "cylinder"],
        )
        self.assertEqual(features[0]["operation"], "new_body")
        self.assertEqual(features[1]["operation"], "cut")
        self.assertEqual(features[1]["participants"], [])
        self.assertEqual(features[1]["center"], ["bore_x", "bore_y"])
        self.assertFalse(any(
            isinstance(value, str) and value.startswith("F")
            for feature in features
            for value in feature.values()
        ))

    def test_cone_boolean_uses_native_csg_operation(self):
        model = ModelIR(
            root=BooleanIR(
                "join",
                PlacementIR(
                    primitive=ConeIR(
                        height=20,
                        diameter=10,
                        top_diameter=0,
                        axis="Z",
                    ),
                    point=(0, 0, 0),
                    anchor=(0, 0, -1),
                    explicit=False,
                ),
                PlacementIR(
                    primitive=BoxIR(10, 10, 10),
                    point=(0, 0, 0),
                    anchor=(0, 0, -1),
                    explicit=False,
                ),
            ),
            parameters=(),
        )

        features = [
            row["def"]
            for row in compile_ir(model, "ConeBooleanTest")["commands"]
            if row["cmd"] == "add_feature"
        ]
        self.assertEqual(
            [feature["type"] for feature in features],
            ["cone", "box"],
        )
        self.assertEqual(features[0]["operation"], "new_body")
        self.assertEqual(features[1]["operation"], "join")



    def test_boolean_with_circle_extrude_tool_uses_native_cut(self):
        tool = ExtrudeIR(
            sketch=SketchIR(
                name="Tool",
                plane=PlaneIR("XY"),
                profiles=(CircleProfileIR(10),),
            ),
            regions=(RegionIR(outer=0),),
            distance=20,
            direction="positive",
        )
        model = ModelIR(
            root=BooleanIR(
                "cut",
                placement(BoxIR(30, 30, 10)),
                tool,
            ),
            parameters=(),
        )

        features = [
            row["def"]
            for row in compile_ir(model, "ExtrudeTool")["commands"]
            if row["cmd"] == "add_feature"
        ]
        self.assertEqual(
            [feature["type"] for feature in features],
            ["box", "sketch", "extrude"],
        )
        self.assertEqual(features[-1]["operation"], "cut")
        self.assertEqual(features[-1]["participants"], [])

    def test_extrude_target_with_primitive_tool(self):
        root = BooleanIR(
            "cut", circle_extrude(40, 10),
            placement(CylinderIR(20, 8, "Z")),
        )
        commands = compile_ir(ModelIR(root=root, parameters=()), "ExtrudeTarget")["commands"]
        self.assertEqual(
            [row["def"]["type"] for row in commands],
            ["sketch", "extrude", "cylinder"],
        )
        self.assertEqual(commands[1]["def"]["operation"], "new_body")
        self.assertEqual(commands[2]["def"]["operation"], "cut")
        self.assertEqual(
            commands[1]["def"]["profiles"][0]["sketch"],
            {"ref": commands[0]["as"] + ".uid"},
        )

    def test_nested_extrudes_use_distinct_logical_bindings(self):
        root = BooleanIR(
            "cut",
            BooleanIR(
                "join",
                circle_extrude(40, 10, offset=2),
                circle_extrude(20, 12, offset=10),
            ),
            circle_extrude(8, 24),
        )
        commands = compile_ir(ModelIR(root=root, parameters=()), "ExtrudeHistory")["commands"]
        bindings = [row["as"] for row in commands if "as" in row]
        self.assertEqual(len(bindings), len(set(bindings)))
        self.assertEqual(len(bindings), 5)
        sketches = [row for row in commands if row["def"]["type"] == "sketch"]
        planes = [row for row in commands if row["def"]["type"] == "construction_plane"]
        extrudes = [row for row in commands if row["def"]["type"] == "extrude"]
        self.assertEqual([row["def"]["operation"] for row in extrudes],
                         ["new_body", "join", "cut"])
        for sketch, extrude in zip(sketches, extrudes):
            self.assertEqual(extrude["def"]["profiles"][0]["sketch"],
                             {"ref": sketch["as"] + ".uid"})
        for sketch, plane in zip(sketches, planes):
            self.assertEqual(sketch["def"]["plane"], {"ref": plane["as"] + ".uid"})
        self.assertEqual(sketches[-1]["def"]["plane"], "xy")

    def test_nested_extrude_configuration_binds_feature_not_sketch(self):
        root = BooleanIR(
            "cut",
            BooleanIR("join", circle_extrude(40, 10),
                      circle_extrude(20, 12, offset=8)),
            circle_extrude(8, 22),
        )
        configuration = ConfigurationIR(
            active="Active",
            columns=(SuppressionColumnIR(FeatureRefIR(("root", "target", "tool"))),),
            rows=(ConfigurationRowIR("Active", (False,)),
                  ConfigurationRowIR("Suppressed", (True,))),
        )
        model = ModelIR(root=root, parameters=(), configuration=configuration)
        commands = compile_ir(model, "ConfiguredExtrude")["commands"]
        bound = [row for row in commands if row.get("as") == "configured_feature"]
        self.assertEqual(len(bound), 1)
        self.assertEqual(bound[0]["def"]["type"], "extrude")
        self.assertEqual(bound[0]["def"]["operation"], "join")

    def test_rotated_extrude_target_fails_closed(self):
        root = BooleanIR("cut", circle_extrude(40, 10, rotation=(90, 0, 0)),
                         placement(CylinderIR(20, 8, "Z")))
        with self.assertRaisesRegex(ModelError, "rotated sketches"):
            compile_ir(ModelIR(root=root, parameters=()), "RotatedExtrude")

    def test_standalone_circle_extrude_preserves_fixed_non_origin_center(self):
        model = ModelIR(
            root=circle_extrude(10, 8, center=(12, -7)),
            parameters=(),
        )
        document = compile_ir(model, "OffsetCircleExtrude")
        sketch = document["commands"][-2]["def"]
        extrude = document["commands"][-1]["def"]
        self.assertEqual(sketch["entities"][0]["at"], [12.0, -7.0])
        self.assertEqual(
            extrude["profiles"][0]["point"],
            [12.0, -7.0],
        )

    def test_standalone_circle_extrude_preserves_parameterized_center_dimensions(self):
        center_x = Parameter("center_x", 13)
        center_y = Parameter("center_y", -6)
        model = ModelIR(
            root=circle_extrude(
                10,
                8,
                center=(center_x + 2, center_y),
            ),
            parameters=(
                ParameterIR("center_x", 13),
                ParameterIR("center_y", -6),
            ),
        )
        document = compile_ir(model, "ParametricCircleCenter")
        sketch = document["commands"][-2]["def"]
        extrude = document["commands"][-1]["def"]

        self.assertEqual(
            [entity["type"] for entity in sketch["entities"]],
            ["point", "point", "circle"],
        )
        self.assertEqual(sketch["entities"][0]["at"], [0.0, 0.0])
        self.assertTrue(sketch["entities"][0]["fixed"])
        self.assertEqual(sketch["entities"][1]["at"], [15.0, -6.0])
        self.assertNotIn("fixed", sketch["entities"][1])
        self.assertEqual(
            [row["type"] for row in sketch["dimensions"]],
            ["horizontal_distance", "vertical_distance", "diameter"],
        )
        self.assertIn("center_x", str(sketch["dimensions"][0]["value"]))
        self.assertEqual(sketch["dimensions"][1]["value"], "center_y")
        self.assertEqual(sketch["dimensions"][2]["value"], 10)
        self.assertEqual(
            extrude["profiles"][0]["point"],
            [15.0, -6.0],
        )

    def test_box_attached_rectangle_finite_join_uses_bound_box_participant(self):
        pad_width = Parameter("pad_width", 20)
        pad_depth = Parameter("pad_depth", 10)
        pad_height = Parameter("pad_height", 8)
        document = compile_ir(
            ModelIR(
                root=box_attached_rectangle_join(
                    width=pad_width,
                    depth=pad_depth,
                    distance=pad_height,
                ),
                parameters=(
                    ParameterIR("pad_width", 20),
                    ParameterIR("pad_depth", 10),
                    ParameterIR("pad_height", 8),
                ),
            ),
            "BoxAttachedRectanglePad",
        )
        self.assertEqual(document["commands"][-1]["def"]["type"], "box")
        stage = document["replay"][0]
        self.assertEqual(stage["bind_face"]["name"], "support_face")
        sketch, extrude = stage["commands"]
        self.assertEqual(sketch["def"]["entities"][0]["at"], [12.0, -6.0])
        self.assertEqual(
            [row["value"] for row in sketch["def"]["dimensions"][:2]],
            ["pad_width", "pad_depth"],
        )
        self.assertEqual(
            extrude["def"]["profiles"][0]["point"],
            [12.0, -6.0],
        )
        self.assertEqual(
            extrude["def"]["extent"],
            {"type": "distance", "distance": "pad_height"},
        )
        self.assertFalse(extrude["def"]["flip"])
        self.assertEqual(extrude["def"]["operation"], "join")
        self.assertEqual(
            extrude["def"]["participants"],
            [{"$mitcad_bind": "body"}],
        )

    def test_box_attached_circle_finite_join_uses_same_qualified_target_path(self):
        document = compile_ir(
            ModelIR(
                root=box_attached_circle_join(),
                parameters=(),
            ),
            "BoxAttachedCirclePad",
        )
        sketch, extrude = document["replay"][0]["commands"]
        self.assertEqual(sketch["def"]["entities"][0]["at"], [6.0, 4.0])
        self.assertEqual(
            extrude["def"]["profiles"][0]["point"],
            [6.0, 4.0],
        )
        self.assertEqual(extrude["def"]["operation"], "join")
        self.assertFalse(extrude["def"]["flip"])

    def test_box_attached_rectangle_through_all_reuses_native_rectangle_transport(self):
        cut_width = Parameter("cut_width", 20)
        cut_depth = Parameter("cut_depth", 10)
        document = compile_ir(
            ModelIR(
                root=box_attached_rectangle_through_all_cut(
                    width=cut_width,
                    depth=cut_depth,
                ),
                parameters=(
                    ParameterIR("cut_width", 20),
                    ParameterIR("cut_depth", 10),
                ),
            ),
            "BoxAttachedRectangle",
        )
        self.assertEqual(len(document["replay"]), 1)
        stage = document["replay"][0]
        self.assertEqual(stage["bind_single_body"], "body")
        self.assertEqual(stage["bind_face"]["name"], "support_face")
        sketch, extrude = stage["commands"]
        self.assertEqual(sketch["def"]["entities"][0]["at"], [12.0, -6.0])
        self.assertEqual(
            [row["type"] for row in sketch["def"]["constraints"]],
            ["horizontal", "vertical", "horizontal", "vertical"],
        )
        self.assertEqual(
            [row["value"] for row in sketch["def"]["dimensions"][:2]],
            ["cut_width", "cut_depth"],
        )
        self.assertEqual(
            extrude["def"]["profiles"][0]["point"],
            [12.0, -6.0],
        )
        self.assertEqual(extrude["def"]["extent"], {"type": "through_all"})
        self.assertTrue(extrude["def"]["flip"])
        self.assertEqual(extrude["def"]["operation"], "cut")
        self.assertEqual(
            extrude["def"]["participants"],
            [{"$mitcad_bind": "body"}],
        )

    def test_attached_rectangle_preserves_parameterized_center_dimensions(self):
        rectangle_x = Parameter("rectangle_x", 12)
        rectangle_y = Parameter("rectangle_y", -6)
        document = compile_ir(
            ModelIR(
                root=box_attached_rectangle_through_all_cut(
                    center=(rectangle_x, rectangle_y),
                ),
                parameters=(
                    ParameterIR("rectangle_x", 12),
                    ParameterIR("rectangle_y", -6),
                ),
            ),
            "ParameterizedAttachedRectangle",
        )
        sketch, extrude = document["replay"][0]["commands"]
        self.assertEqual(sketch["def"]["entities"][0]["at"], [0.0, 0.0])
        self.assertEqual(sketch["def"]["entities"][1]["at"], [12.0, -6.0])
        self.assertEqual(
            [row["type"] for row in sketch["def"]["dimensions"]],
            [
                "length", "length",
                "horizontal_distance", "vertical_distance",
                "horizontal_distance", "vertical_distance",
            ],
        )
        self.assertEqual(sketch["def"]["dimensions"][2]["value"], "rectangle_x")
        self.assertEqual(sketch["def"]["dimensions"][3]["value"], "rectangle_y")
        self.assertEqual(extrude["def"]["profiles"][0]["point"], [12.0, -6.0])

    def test_attached_circle_through_all_preserves_fixed_non_origin_center(self):
        document = compile_ir(
            ModelIR(
                root=box_attached_circle_through_all_cut(center=(15, -6)),
                parameters=(),
            ),
            "OffsetAttachedCircle",
        )
        sketch, extrude = document["replay"][0]["commands"]
        self.assertEqual(sketch["def"]["entities"][0]["at"], [15.0, -6.0])
        self.assertEqual(
            extrude["def"]["profiles"][0]["point"],
            [15.0, -6.0],
        )

    def test_attached_circle_preserves_parameterized_center_dimensions(self):
        circle_x = Parameter("circle_x", 15)
        root = box_attached_circle_through_all_cut(center=(circle_x, 0))
        document = compile_ir(
            ModelIR(
                root=root,
                parameters=(ParameterIR("circle_x", 15),),
            ),
            "ParameterizedCircleCenter",
        )
        sketch, extrude = document["replay"][0]["commands"]
        self.assertEqual(
            [entity["type"] for entity in sketch["def"]["entities"]],
            ["point", "point", "circle"],
        )
        self.assertEqual(sketch["def"]["entities"][0]["at"], [0.0, 0.0])
        self.assertEqual(sketch["def"]["entities"][1]["at"], [15.0, 0.0])
        self.assertEqual(
            [row["type"] for row in sketch["def"]["dimensions"]],
            ["horizontal_distance", "vertical_distance", "diameter"],
        )
        self.assertEqual(sketch["def"]["dimensions"][0]["value"], "circle_x")
        self.assertEqual(sketch["def"]["dimensions"][1]["value"], 0)
        self.assertEqual(extrude["def"]["profiles"][0]["point"], [15.0, 0.0])

    def test_parameterized_multi_circle_center_remains_fail_closed(self):
        circle_x = Parameter("circle_x", 4)
        root = ExtrudeIR(
            sketch=SketchIR(
                name="ParameterizedAnnulus",
                plane=PlaneIR("XY"),
                profiles=(
                    CircleProfileIR(20, center=(circle_x, 0)),
                    CircleProfileIR(10, center=(circle_x, 0)),
                ),
            ),
            regions=(RegionIR(outer=0, holes=(1,)),),
            distance=8,
            direction="positive",
        )
        with self.assertRaisesRegex(
            ModelError,
            "parameterized Circle center currently requires one profile",
        ):
            compile_ir(
                ModelIR(
                    root=root,
                    parameters=(ParameterIR("circle_x", 4),),
                ),
                "ParameterizedAnnulus",
            )

    def test_shifted_concentric_circle_region_uses_center_relative_selector(self):
        root = ExtrudeIR(
            sketch=SketchIR(
                name="ShiftedAnnulus",
                plane=PlaneIR("XY"),
                profiles=(
                    CircleProfileIR(20, center=(4, -3)),
                    CircleProfileIR(10, center=(4, -3)),
                ),
            ),
            regions=(RegionIR(outer=0, holes=(1,)),),
            distance=8,
            direction="positive",
        )
        document = compile_ir(
            ModelIR(root=root, parameters=()),
            "ShiftedAnnulus",
        )
        sketch = document["commands"][-2]["def"]
        extrude = document["commands"][-1]["def"]
        self.assertEqual(sketch["entities"][0]["at"], [4.0, -3.0])
        self.assertEqual(
            extrude["profiles"][0]["point"],
            [11.5, -3.0],
        )

    def test_multi_circle_extrude_requires_one_shared_fixed_center(self):
        root = ExtrudeIR(
            sketch=SketchIR(
                name="NonConcentric",
                plane=PlaneIR("XY"),
                profiles=(
                    CircleProfileIR(20, center=(4, 0)),
                    CircleProfileIR(8, center=(5, 0)),
                ),
            ),
            regions=(RegionIR(outer=0, holes=(1,)),),
            distance=8,
            direction="positive",
        )
        with self.assertRaisesRegex(
            ModelError,
            "requires one shared center",
        ):
            compile_ir(
                ModelIR(root=root, parameters=()),
                "NonConcentricCircleExtrude",
            )

    def test_rectangle_extrude_preserves_parameter_dimensions(self):
        width = Parameter("width", 40)
        depth = Parameter("depth", 20)
        height = Parameter("height", 8)
        model = ModelIR(
            root=rectangle_extrude(width, depth, height),
            parameters=(
                ParameterIR("width", 40),
                ParameterIR("depth", 20),
                ParameterIR("height", 8),
            ),
        )

        document = compile_ir(model, "RectangleExtrude")
        self.assertEqual(
            [row["cmd"] for row in document["commands"][:3]],
            ["add_parameter", "add_parameter", "add_parameter"],
        )
        sketch = document["commands"][-2]["def"]
        extrude = document["commands"][-1]["def"]
        self.assertEqual(sketch["type"], "sketch")
        self.assertEqual(
            [row["type"] for row in sketch["constraints"]],
            ["horizontal", "vertical", "horizontal", "vertical"],
        )
        self.assertEqual(
            [row["value"] for row in sketch["dimensions"][:2]],
            ["width", "depth"],
        )
        self.assertIn("width", str(sketch["dimensions"][2]["value"]))
        self.assertIn("depth", str(sketch["dimensions"][3]["value"]))
        self.assertEqual(
            extrude["extent"],
            {"type": "distance", "distance": "height"},
        )

    def test_rectangle_extrude_preserves_parameterized_center_dimensions(self):
        width = Parameter("width", 40)
        depth = Parameter("depth", 20)
        center_x = Parameter("center_x", 10)
        center_y = Parameter("center_y", -4)
        model = ModelIR(
            root=rectangle_extrude(
                width,
                depth,
                8,
                center=(center_x + 2, center_y),
            ),
            parameters=(
                ParameterIR("width", 40),
                ParameterIR("depth", 20),
                ParameterIR("center_x", 10),
                ParameterIR("center_y", -4),
            ),
        )

        document = compile_ir(model, "ParametricRectangleCenter")
        sketch = document["commands"][-2]["def"]
        extrude = document["commands"][-1]["def"]
        self.assertEqual(
            [entity["type"] for entity in sketch["entities"]],
            ["point", "point", "point", "point", "point", "point",
             "line", "line", "line", "line"],
        )
        self.assertEqual(sketch["entities"][0]["at"], [0.0, 0.0])
        self.assertTrue(sketch["entities"][0]["fixed"])
        self.assertEqual(sketch["entities"][1]["at"], [12.0, -4.0])
        self.assertNotIn("fixed", sketch["entities"][1])
        self.assertEqual(
            [row["type"] for row in sketch["dimensions"]],
            [
                "length", "length",
                "horizontal_distance", "vertical_distance",
                "horizontal_distance", "vertical_distance",
            ],
        )
        self.assertEqual(sketch["dimensions"][0]["value"], "width")
        self.assertEqual(sketch["dimensions"][1]["value"], "depth")
        self.assertIn("center_x", str(sketch["dimensions"][2]["value"]))
        self.assertEqual(sketch["dimensions"][3]["value"], "center_y")
        self.assertIn("width", str(sketch["dimensions"][4]["value"]))
        self.assertIn("depth", str(sketch["dimensions"][5]["value"]))
        self.assertEqual(
            extrude["profiles"][0]["point"],
            [12.0, -4.0],
        )

    def test_rectangle_extrude_supports_finite_direction_semantics(self):
        cases = (
            ("positive", {"type": "distance", "distance": 8}),
            ("negative", {"type": "distance", "distance": -8}),
            (
                "symmetric",
                {"type": "symmetric", "distance": 8, "full_length": True},
            ),
        )
        for direction, extent in cases:
            with self.subTest(direction=direction):
                model = ModelIR(
                    root=rectangle_extrude(40, 20, 8, direction=direction),
                    parameters=(),
                )
                document = compile_ir(model, "RectangleDirection")
                self.assertEqual(document["commands"][-1]["def"]["extent"], extent)

    def test_rectangle_extrude_uses_path_local_binding_as_boolean_tool(self):
        root = BooleanIR(
            "cut",
            placement(BoxIR(60, 40, 10)),
            rectangle_extrude(12, 8, 20, center=(3, -2)),
        )
        commands = compile_ir(
            ModelIR(root=root, parameters=()),
            "RectangleBoolean",
        )["commands"]
        sketch = next(row for row in commands if row["def"]["type"] == "sketch")
        extrude = next(row for row in commands if row["def"]["type"] == "extrude")
        self.assertNotEqual(sketch["as"], "sk")
        self.assertEqual(
            extrude["def"]["profiles"][0]["sketch"],
            {"ref": sketch["as"] + ".uid"},
        )
        self.assertEqual(extrude["def"]["operation"], "cut")
        self.assertEqual(extrude["def"]["profiles"][0]["point"], [3.0, -2.0])

    def test_rectangle_extrude_preserves_fixed_non_origin_center(self):
        model = ModelIR(
            root=rectangle_extrude(40, 20, 8, center=(12, -6)),
            parameters=(),
        )
        document = compile_ir(model, "OffsetRectangle")
        sketch = document["commands"][-2]["def"]
        extrude = document["commands"][-1]["def"]
        self.assertEqual(sketch["entities"][0]["at"], [12.0, -6.0])
        self.assertEqual(sketch["entities"][1]["at"], [-8.0, -16.0])
        self.assertEqual(sketch["entities"][3]["at"], [32.0, 4.0])
        self.assertEqual(
            [row["value"] for row in sketch["dimensions"][2:]],
            [-20.0, -10.0],
        )
        self.assertEqual(
            extrude["profiles"][0]["point"],
            [12.0, -6.0],
        )

    def test_boolean_extrude_tool_keeps_unqualified_profile_fail_closed(self):
        tool = ExtrudeIR(
            sketch=SketchIR(
                name="Tool",
                plane=PlaneIR("XY"),
                profiles=(RoundedRectangleProfileIR(10, 10, 2),),
            ),
            regions=(RegionIR(outer=0),),
            distance=5,
            direction="positive",
        )
        model = ModelIR(
            root=BooleanIR(
                "join",
                placement(BoxIR(30, 30, 10)),
                tool,
            ),
            parameters=(),
        )
        with self.assertRaisesRegex(
            ModelError,
            "requires one qualified profile family",
        ):
            compile_ir(model, "UnsupportedExtrudeTool")


    def test_rectangle_extrude_target_supports_attached_circle_through_all(self):
        width = Parameter("width", 100)
        depth = Parameter("depth", 60)
        thickness = Parameter("thickness", 10)
        spacing = Parameter("spacing", 40)
        root = rectangle_target_attached_circle_through_all_cut(
            width=width,
            depth=depth,
            thickness=thickness,
            spacing=spacing,
        )
        document = compile_ir(
            ModelIR(
                root=root,
                parameters=(
                    ParameterIR("width", 100),
                    ParameterIR("depth", 60),
                    ParameterIR("thickness", 10),
                    ParameterIR("spacing", 40),
                ),
            ),
            "AnchoredHoleSource",
        )

        base_sketch = document["commands"][-2]["def"]
        base_extrude = document["commands"][-1]["def"]
        self.assertEqual(base_sketch["type"], "sketch")
        self.assertEqual(base_extrude["type"], "extrude")
        self.assertEqual(base_extrude["operation"], "new_body")
        self.assertEqual(
            [row["type"] for row in base_sketch["dimensions"]],
            [
                "length", "length",
                "horizontal_distance", "vertical_distance",
                "horizontal_distance", "vertical_distance",
            ],
        )
        self.assertIn("width", str(base_sketch["dimensions"][2]["value"]))
        self.assertIn("depth", str(base_sketch["dimensions"][3]["value"]))
        self.assertEqual(base_extrude["extent"], {
            "type": "distance",
            "distance": "thickness",
        })

        self.assertEqual(len(document["replay"]), 1)
        stage = document["replay"][0]
        self.assertEqual(stage["bind_single_body"], "body")
        self.assertEqual(stage["bind_face"]["face"]["normal"], [0, 0, 1])
        hole_sketch, cut = stage["commands"]
        self.assertEqual(
            [row["type"] for row in hole_sketch["def"]["dimensions"]],
            ["horizontal_distance", "vertical_distance", "diameter"],
        )
        self.assertIn("width", str(hole_sketch["def"]["dimensions"][0]["value"]))
        self.assertIn("depth", str(hole_sketch["def"]["dimensions"][1]["value"]))
        self.assertIn("spacing", str(hole_sketch["def"]["dimensions"][1]["value"]))
        self.assertEqual(cut["def"]["extent"], {"type": "through_all"})
        self.assertTrue(cut["def"]["flip"])
        self.assertEqual(cut["def"]["operation"], "cut")
        self.assertEqual(cut["def"]["participants"], [{"$mitcad_bind": "body"}])

    def test_rectangle_extrude_target_history_keeps_other_forms_fail_closed(self):
        cases = (
            rectangle_target_attached_circle_through_all_cut(
                target_direction="symmetric",
            ),
            rectangle_target_attached_circle_through_all_cut(
                target_direction="negative",
            ),
            rectangle_target_attached_circle_through_all_cut(
                target_plane=PlaneIR("XZ"),
            ),
            rectangle_target_attached_circle_through_all_cut(
                target_profile=RoundedRectangleProfileIR(100, 60, 5),
            ),
        )
        for root in cases:
            with self.subTest(target=root.target):
                with self.assertRaisesRegex(
                    ModelError,
                    "qualified standalone CircleProfileIR Extrude or one positive "
                    "finite XY RectangleProfileIR Extrude",
                ):
                    compile_ir(
                        ModelIR(root=root, parameters=()),
                        "UnsupportedRectangleTarget",
                    )

    def test_top_attached_circle_join_binds_native_face_and_body(self):
        document = compile_ir(
            ModelIR(root=attached_circle_join(), parameters=()),
            "RoundTopSketch",
        )
        self.assertEqual(
            [row["def"]["type"] for row in document["commands"]],
            ["sketch", "extrude"],
        )
        self.assertEqual(len(document["replay"]), 1)
        stage = document["replay"][0]
        self.assertEqual(stage["bind_single_body"], "body")
        self.assertEqual(
            stage["bind_face"],
            {
                "name": "support_face",
                "body": "body",
                "face": {
                    "surface": "plane",
                    "normal": [0, 0, 1],
                    "normal_tolerance": 1e-6,
                },
            },
        )
        sketch, extrude = stage["commands"]
        self.assertEqual(
            sketch["def"]["plane"],
            {
                "face": {"$mitcad_bind": "support_face"},
                "body": {"$mitcad_bind": "body"},
            },
        )
        self.assertEqual(sketch["def"]["dimensions"][0]["value"], 44)
        self.assertEqual(extrude["def"]["operation"], "join")
        self.assertEqual(
            extrude["def"]["participants"],
            [{"$mitcad_bind": "body"}],
        )
        self.assertEqual(
            extrude["def"]["extent"],
            {"type": "distance", "distance": 16},
        )

    def test_top_attached_circle_through_all_cut_flips_into_target(self):
        document = compile_ir(
            ModelIR(root=attached_circle_through_all_cut(), parameters=()),
            "AttachedThroughAll",
        )
        self.assertEqual(len(document["replay"]), 1)
        stage = document["replay"][0]
        self.assertEqual(stage["bind_single_body"], "body")
        self.assertEqual(stage["bind_face"]["name"], "support_face")
        sketch, extrude = stage["commands"]
        self.assertEqual(
            sketch["def"]["plane"],
            {
                "face": {"$mitcad_bind": "support_face"},
                "body": {"$mitcad_bind": "body"},
            },
        )
        self.assertEqual(extrude["def"]["extent"], {"type": "through_all"})
        self.assertTrue(extrude["def"]["flip"])
        self.assertEqual(extrude["def"]["operation"], "cut")
        self.assertEqual(
            extrude["def"]["participants"],
            [{"$mitcad_bind": "body"}],
        )

    def test_box_target_top_attached_fixed_polygon_through_all(self):
        document = compile_ir(
            ModelIR(root=box_attached_polygon_through_all_cut(), parameters=()),
            "AttachedPolygonThroughAll",
        )
        self.assertEqual(
            [row["def"]["type"] for row in document["commands"]],
            ["box"],
        )
        stage = document["replay"][0]
        sketch, extrude = stage["commands"]
        self.assertEqual(sketch["def"]["type"], "sketch")
        self.assertEqual(
            [row["type"] for row in sketch["def"]["entities"]],
            ["point", "point", "point", "point", "line", "line", "line", "line"],
        )
        self.assertTrue(
            all(
                row.get("fixed") is True
                for row in sketch["def"]["entities"]
                if row["type"] == "point"
            )
        )
        self.assertEqual(sketch["def"]["dimensions"], [])
        self.assertEqual(extrude["def"]["extent"], {"type": "through_all"})
        self.assertTrue(extrude["def"]["flip"])
        self.assertEqual(extrude["def"]["operation"], "cut")
        self.assertEqual(
            extrude["def"]["participants"],
            [{"$mitcad_bind": "body"}],
        )

    def test_attached_parameterized_polygon_remains_fail_closed(self):
        half = Parameter("half", 10)
        root = box_attached_polygon_through_all_cut(
            points=(
                (-half, -8),
                (half, -8),
                (half, 8),
                (-half, 8),
            )
        )
        with self.assertRaisesRegex(
            ModelError,
            "fixed Mitcad Polygon transport does not accept parameterized points",
        ):
            compile_ir(
                ModelIR(
                    root=root,
                    parameters=(ParameterIR("half", 10),),
                ),
                "ParameterizedAttachedPolygon",
            )

    def test_box_target_top_attached_through_all_reuses_bound_face_cut(self):
        document = compile_ir(
            ModelIR(root=box_attached_circle_through_all_cut(), parameters=()),
            "BoxAttachedThroughAll",
        )
        self.assertEqual(
            [row["def"]["type"] for row in document["commands"]],
            ["box"],
        )
        self.assertEqual(document["commands"][0]["def"]["operation"], "new_body")
        stage = document["replay"][0]
        self.assertEqual(stage["bind_single_body"], "body")
        self.assertEqual(stage["bind_face"]["name"], "support_face")
        sketch, extrude = stage["commands"]
        self.assertEqual(
            sketch["def"]["plane"],
            {
                "face": {"$mitcad_bind": "support_face"},
                "body": {"$mitcad_bind": "body"},
            },
        )
        self.assertEqual(sketch["def"]["dimensions"][0]["value"], 8)
        self.assertEqual(extrude["def"]["extent"], {"type": "through_all"})
        self.assertTrue(extrude["def"]["flip"])
        self.assertEqual(extrude["def"]["operation"], "cut")
        self.assertEqual(
            extrude["def"]["participants"],
            [{"$mitcad_bind": "body"}],
        )

    def test_post_chamfer_attached_cut_uses_two_ordered_replay_stages(self):
        document = compile_ir(
            ModelIR(
                root=chamfered_box_attached_circle_through_all_cut(),
                parameters=(),
            ),
            "TopSketchAfterChamfer",
        )
        self.assertEqual(len(document["replay"]), 2)

        chamfer_stage, attached_stage = document["replay"]
        self.assertEqual(chamfer_stage["bind_single_body"], "body")
        self.assertEqual(
            chamfer_stage["bind_parallel_edges"],
            {
                "name": "parallel_edges",
                "body": "body",
                "axis": "Z",
                "expected": 4,
            },
        )
        self.assertNotIn("bind_face", chamfer_stage)
        self.assertEqual(
            chamfer_stage["commands"][0]["def"]["type"],
            "chamfer",
        )

        self.assertEqual(attached_stage["bind_single_body"], "body")
        self.assertEqual(
            attached_stage["bind_face"]["face"]["normal"],
            [0, 0, 1],
        )
        sketch, extrude = attached_stage["commands"]
        self.assertEqual(sketch["def"]["type"], "sketch")
        self.assertEqual(extrude["def"]["type"], "extrude")
        self.assertEqual(extrude["def"]["extent"], {"type": "through_all"})
        self.assertTrue(extrude["def"]["flip"])
        self.assertEqual(extrude["def"]["operation"], "cut")
        self.assertEqual(
            extrude["def"]["participants"],
            [{"$mitcad_bind": "body"}],
        )

    def test_post_chamfer_attached_cut_keeps_other_chamfer_history_fail_closed(self):
        with self.assertRaisesRegex(
            ModelError,
            "equal-distance Z-parallel Box chamfer",
        ):
            compile_ir(
                ModelIR(
                    root=chamfered_box_attached_circle_through_all_cut(
                        chamfer_edges=FaceBoundaryIR(("top",)),
                    ),
                    parameters=(),
                ),
                "UnsupportedChamferHistory",
            )

    def test_post_fillet_attached_cut_uses_two_ordered_replay_stages(self):
        document = compile_ir(
            ModelIR(
                root=filleted_box_attached_circle_through_all_cut(),
                parameters=(),
            ),
            "TopSketchAfterFillet",
        )
        self.assertEqual(len(document["replay"]), 2)

        fillet_stage, attached_stage = document["replay"]
        self.assertEqual(fillet_stage["bind_single_body"], "body")
        self.assertEqual(
            fillet_stage["bind_parallel_edges"],
            {
                "name": "parallel_edges",
                "body": "body",
                "axis": "Z",
                "expected": 4,
            },
        )
        self.assertNotIn("bind_face", fillet_stage)
        self.assertEqual(
            fillet_stage["commands"][0]["def"]["type"],
            "fillet",
        )
        self.assertEqual(fillet_stage["commands"][0]["def"]["radius"], 8)

        self.assertEqual(attached_stage["bind_single_body"], "body")
        self.assertEqual(
            attached_stage["bind_face"]["face"]["normal"],
            [0, 0, 1],
        )
        sketch, extrude = attached_stage["commands"]
        self.assertEqual(sketch["def"]["type"], "sketch")
        self.assertEqual(extrude["def"]["type"], "extrude")
        self.assertEqual(extrude["def"]["extent"], {"type": "through_all"})
        self.assertTrue(extrude["def"]["flip"])
        self.assertEqual(extrude["def"]["operation"], "cut")
        self.assertEqual(
            extrude["def"]["participants"],
            [{"$mitcad_bind": "body"}],
        )

    def test_post_fillet_attached_cut_keeps_other_fillet_history_fail_closed(self):
        with self.assertRaisesRegex(
            ModelError,
            "Z-parallel Box fillet",
        ):
            compile_ir(
                ModelIR(
                    root=filleted_box_attached_circle_through_all_cut(
                        fillet_edges=FaceBoundaryIR(("top",)),
                    ),
                    parameters=(),
                ),
                "UnsupportedFilletHistory",
            )

    def test_post_fillet_finite_cut_remains_fail_closed(self):
        through_all = filleted_box_attached_circle_through_all_cut()
        finite = ExtrudeIR(
            sketch=through_all.sketch,
            regions=through_all.regions,
            distance=4,
            direction="negative",
            operation="cut",
            target=through_all.target,
            through_all=False,
        )
        with self.assertRaisesRegex(
            ModelError,
            "modifier history currently requires TOP through-all cut",
        ):
            compile_ir(
                ModelIR(root=finite, parameters=()),
                "UnsupportedFinitePostFillet",
            )

    def test_attached_through_all_non_box_placement_target_fails_closed(self):
        with self.assertRaisesRegex(
            ModelError,
            "Circle/Rectangle Extrude target, a Box target",
        ):
            compile_ir(
                ModelIR(
                    root=cylinder_attached_circle_through_all_cut(),
                    parameters=(),
                ),
                "UnsupportedAttachedTarget",
            )

    def test_top_attached_positive_finite_cut_remains_outside_qualified_slice(self):
        positive = attached_circle_finite_cut()
        positive = ExtrudeIR(
            sketch=positive.sketch,
            regions=positive.regions,
            distance=positive.distance,
            direction="positive",
            operation=positive.operation,
            target=positive.target,
        )
        with self.assertRaisesRegex(
            ModelError,
            "requires positive finite join or negative finite/through-all cut semantics",
        ):
            compile_ir(
                ModelIR(root=positive, parameters=()),
                "PositiveFiniteAttachedCut",
            )

    def test_top_attached_negative_finite_circle_cut_on_extrude_target_uses_inward_flip(self):
        document = compile_ir(
            ModelIR(root=attached_circle_finite_cut(), parameters=()),
            "FiniteAttachedCut",
        )
        _sketch, extrude = document["replay"][0]["commands"]
        self.assertEqual(
            extrude["def"]["extent"],
            {"type": "distance", "distance": 5},
        )
        self.assertTrue(extrude["def"]["flip"])
        self.assertEqual(extrude["def"]["operation"], "cut")
        self.assertEqual(
            extrude["def"]["participants"],
            [{"$mitcad_bind": "body"}],
        )

    def test_box_attached_negative_finite_circle_cut_uses_same_inward_semantics(self):
        document = compile_ir(
            ModelIR(
                root=box_attached_circle_finite_cut(),
                parameters=(),
            ),
            "BoxFiniteCircleCut",
        )
        sketch, extrude = document["replay"][0]["commands"]
        self.assertEqual(sketch["def"]["entities"][0]["at"], [6.0, 4.0])
        self.assertEqual(extrude["def"]["profiles"][0]["point"], [6.0, 4.0])
        self.assertEqual(extrude["def"]["extent"], {"type": "distance", "distance": 5})
        self.assertTrue(extrude["def"]["flip"])
        self.assertEqual(extrude["def"]["operation"], "cut")

    def test_box_attached_negative_finite_rectangle_cut_preserves_native_dimensions(self):
        pocket_width = Parameter("pocket_width", 20)
        pocket_depth = Parameter("pocket_depth", 10)
        pocket_height = Parameter("pocket_height", 5)
        document = compile_ir(
            ModelIR(
                root=box_attached_rectangle_finite_cut(
                    width=pocket_width,
                    depth=pocket_depth,
                    distance=pocket_height,
                ),
                parameters=(
                    ParameterIR("pocket_width", 20),
                    ParameterIR("pocket_depth", 10),
                    ParameterIR("pocket_height", 5),
                ),
            ),
            "BoxFiniteRectangleCut",
        )
        sketch, extrude = document["replay"][0]["commands"]
        self.assertEqual(sketch["def"]["entities"][0]["at"], [12.0, -6.0])
        self.assertEqual(
            [row["value"] for row in sketch["def"]["dimensions"][:2]],
            ["pocket_width", "pocket_depth"],
        )
        self.assertEqual(extrude["def"]["profiles"][0]["point"], [12.0, -6.0])
        self.assertEqual(
            extrude["def"]["extent"],
            {"type": "distance", "distance": "pocket_height"},
        )
        self.assertTrue(extrude["def"]["flip"])
        self.assertEqual(extrude["def"]["operation"], "cut")

    def test_attached_circle_non_top_support_fails_closed(self):
        with self.assertRaisesRegex(
            ModelError,
            "requires positive finite join or negative finite/through-all cut semantics",
        ):
            compile_ir(
                ModelIR(root=attached_circle_join(parent="bottom"), parameters=()),
                "BottomAttached",
            )

    def test_attached_circle_negative_direction_fails_closed(self):
        with self.assertRaisesRegex(
            ModelError,
            "requires positive finite join or negative finite/through-all cut semantics",
        ):
            compile_ir(
                ModelIR(root=attached_circle_join(direction="negative"), parameters=()),
                "NegativeAttached",
            )

    def test_parallel_edge_fillet_uses_runtime_edge_binding(self):
        radius = Parameter("radius", 2)
        model = ModelIR(
            root=FilletIR(
                base=placement(BoxIR(50, 40, 20)),
                radius=radius,
                edges=ParallelEdgeSetIR("Z"),
            ),
            parameters=(ParameterIR("radius", 2),),
        )
        document = compile_ir(model, "Fillet")
        stage = document["replay"][0]
        self.assertEqual(
            stage["bind_parallel_edges"],
            {
                "name": "parallel_edges",
                "body": "body",
                "axis": "Z",
                "expected": 4,
            },
        )
        definition = stage["commands"][0]["def"]
        self.assertEqual(definition["type"], "fillet")
        self.assertEqual(
            definition["edges"],
            {"$mitcad_bind": "parallel_edges"},
        )
        self.assertEqual(definition["radius"], "radius")

    def test_parallel_edge_chamfer_reuses_runtime_edge_binding(self):
        distance = Parameter("distance", 2)
        model = ModelIR(
            root=ChamferIR(
                base=placement(BoxIR(60, 40, 12)),
                distance=distance,
                edges=ParallelEdgeSetIR("Z"),
            ),
            parameters=(ParameterIR("distance", 2),),
        )
        document = compile_ir(model, "VerticalEdgeChamfer")
        stage = document["replay"][0]
        self.assertEqual(
            stage["bind_parallel_edges"],
            {
                "name": "parallel_edges",
                "body": "body",
                "axis": "Z",
                "expected": 4,
            },
        )
        definition = stage["commands"][0]["def"]
        self.assertEqual(definition["type"], "chamfer")
        self.assertEqual(
            definition["edges"],
            {"$mitcad_bind": "parallel_edges"},
        )
        self.assertEqual(
            definition["size"],
            {"type": "equal_distance", "distance": "distance"},
        )

    def test_parallel_edge_chamfer_keeps_unqualified_variants_fail_closed(self):
        cases = (
            ChamferIR(
                base=placement(BoxIR(60, 40, 12)),
                distance=2,
                edges=ParallelEdgeSetIR("X"),
            ),
            ChamferIR(
                base=placement(BoxIR(60, 40, 12)),
                distance=1,
                distance2=2,
                edges=ParallelEdgeSetIR("Z"),
            ),
        )
        for node in cases:
            with self.subTest(axis=node.edges.axis, distance2=node.distance2):
                with self.assertRaises(ModelError):
                    compile_ir(
                        ModelIR(root=node, parameters=()),
                        "UnsupportedParallelChamfer",
                    )

    def test_asymmetric_face_chamfer_keeps_reference_face_and_flip(self):
        model = ModelIR(
            root=ChamferIR(
                base=placement(BoxIR(60, 40, 12)),
                distance=0.18,
                distance2=0.65,
                flip=True,
                edges=FaceBoundaryIR(("top",)),
            ),
            parameters=(),
        )
        stage = compile_ir(model, "Chamfer")["replay"][0]
        boundary = stage["bind_face_boundary_edges"]
        self.assertEqual(boundary["face"]["normal"], [0, 0, 1])
        self.assertEqual(boundary["face_name"], "reference_face")
        chamfer = stage["commands"][0]["def"]["sets"][0]
        self.assertEqual(
            chamfer["size"],
            {
                "type": "two_distances",
                "distance1": 0.18,
                "distance2": 0.65,
            },
        )
        self.assertEqual(
            chamfer["reference_face"],
            {"$mitcad_bind": "reference_face"},
        )
        self.assertTrue(chamfer["flip"])

    def test_unqualified_modifier_selectors_fail_closed(self):
        cases = (
            ChamferIR(
                base=placement(BoxIR(60, 40, 12)),
                distance=1,
                edges=DirectionPairEdgeSetIR(((-1, -1, 0),)),
            ),
            ChamferIR(
                base=placement(BoxIR(60, 40, 12)),
                distance=1,
                edges=ProfileEdgeSetIR(("top",), "segments", "both"),
            ),
        )
        for node in cases:
            with self.subTest(selector=type(node.edges).__name__):
                with self.assertRaises(ModelError):
                    compile_ir(ModelIR(root=node, parameters=()), "Unsupported")

if __name__ == "__main__":
    unittest.main()
