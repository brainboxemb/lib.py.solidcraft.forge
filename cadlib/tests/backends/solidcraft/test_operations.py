"""SolidCraft modifier/selector lowering starts at semantic IR."""
import unittest

from scpf.backends.solidcraft import compile_ir
from scpf.compiler import ModelError
from scpf.core import Parameter
from scpf.ir import (
    BoxIR,
    ChamferIR,
    CylinderIR,
    DirectionPairEdgeSetIR,
    ExplicitEdgePicksIR,
    ExtrudeIR,
    FaceBoundaryIR,
    FaceSetIR,
    FilletIR,
    ModelIR,
    ParameterIR,
    ParallelEdgeSetIR,
    PlaneIR,
    PlacementIR,
    PolygonProfileIR,
    ProfileEdgeSetIR,
    RegionIR,
    ShellIR,
    SketchIR,
)


def box():
    return PlacementIR(
        primitive=BoxIR(80, 50, 8),
        point=(0, 0, 0),
        anchor=(0, 0, 0),
        explicit=False,
    )


def polygon_extrude(*, ids=None):
    points = ((0, 0), (10, 0), (10, 10), (0, 10))
    return ExtrudeIR(
        sketch=SketchIR(
            name="Profile",
            plane=PlaneIR("XZ"),
            profiles=(PolygonProfileIR(points=points, segment_ids=ids),),
        ),
        regions=(RegionIR(outer=0),),
        distance=8,
        direction="symmetric",
    )


class SolidCraftOperationLoweringTests(unittest.TestCase):
    def test_box_edge_selector_family_lowers_deterministically(self):
        cases = (
            (
                ParallelEdgeSetIR("Z"),
                [
                    [-40.0, -25.0, 0.0],
                    [40.0, -25.0, 0.0],
                    [40.0, 25.0, 0.0],
                    [-40.0, 25.0, 0.0],
                ],
            ),
            (
                DirectionPairEdgeSetIR(((-1, -1, 0),)),
                [[-40.0, -25.0, 0.0]],
            ),
            (
                ExplicitEdgePicksIR(((-40, -25, 0),)),
                [[-40, -25, 0]],
            ),
        )
        for selector, expected in cases:
            for node_type, command in (
                (FilletIR, "solid.fillet"),
                (ChamferIR, "solid.chamfer"),
            ):
                with self.subTest(selector=selector, operation=node_type.__name__):
                    node = node_type(
                        base=box(),
                        **({"radius": 2} if node_type is FilletIR else {"distance": 2}),
                        edges=selector,
                    )
                    document = compile_ir(
                        ModelIR(root=node, parameters=()),
                        "Body",
                    )
                    params = next(
                        row["params"]
                        for row in document["commands"]
                        if row["command"] == command
                    )
                    self.assertEqual(params["edges"], expected)

    def test_asymmetric_profile_chamfer_keeps_symbolic_distances(self):
        primary = Parameter("primary", 0.18)
        secondary = Parameter("secondary", 0.65)
        base = polygon_extrude(ids=("bottom", "right", "top", "left"))
        node = ChamferIR(
            base=base,
            distance=primary,
            distance2=secondary,
            flip=True,
            edges=ProfileEdgeSetIR(("top",), "segments", "both"),
        )
        document = compile_ir(
            ModelIR(
                root=node,
                parameters=(
                    ParameterIR("primary", 0.18),
                    ParameterIR("secondary", 0.65),
                ),
            ),
            "Taper",
        )
        params = next(
            row["params"]
            for row in document["commands"]
            if row["command"] == "solid.chamfer"
        )
        self.assertEqual(params["distance"], "primary")
        self.assertEqual(params["distance2"], "secondary")
        self.assertTrue(params["flip"])
        self.assertEqual(len(params["edges"]), 2)

    def test_profile_selection_fails_closed_for_missing_names_or_ids(self):
        cases = (
            (
                polygon_extrude(ids=("bottom", "right", "top", "left")),
                ProfileEdgeSetIR(("missing*",), "segments", "both"),
                "no polygon segment or vertex matches",
            ),
            (
                polygon_extrude(),
                ProfileEdgeSetIR(("top",), "segments", "both"),
                "must define ids",
            ),
        )
        for base, selector, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(ModelError, message):
                    compile_ir(
                        ModelIR(
                            root=ChamferIR(
                                base=base,
                                distance=1,
                                edges=selector,
                            ),
                            parameters=(),
                        ),
                        "ProfileSelection",
                    )

    def test_face_boundary_queries_preserve_native_face_vocabulary(self):
        for faces, normals in (
            (("top",), [[0, 0, 1]]),
            (("front", "back"), [[0, -1, 0], [0, 1, 0]]),
        ):
            with self.subTest(faces=faces):
                document = compile_ir(
                    ModelIR(
                        root=ChamferIR(
                            base=box(),
                            distance=1.5,
                            edges=FaceBoundaryIR(faces),
                        ),
                        parameters=(),
                    ),
                    "Body",
                )
                queries = [
                    row for row in document["commands"]
                    if row["command"] == "model.faces"
                ]
                self.assertEqual(
                    [
                        row["bind"][f"$topology_face_{index}"]["where"]["plane_normal"]
                        for index, row in enumerate(queries, start=1)
                    ],
                    normals,
                )
                if len(faces) == 2:
                    edges = [
                        row for row in document["commands"]
                        if row["command"] == "model.edges"
                    ]
                    self.assertEqual(
                        edges[1]["bind"]["$topology_edges_2"]["prepend"],
                        "$topology_edges_1",
                    )

    def test_shell_supports_two_open_axial_faces_for_hollow_primitives(self):
        cases = (
            (
                PlacementIR(
                    primitive=CylinderIR(50, 30, "X"),
                    point=(0, 0, 0),
                    anchor=(0, 0, 0),
                    explicit=False,
                ),
                ("left", "right"),
                ([-1, 0, 0], [1, 0, 0]),
            ),
            (
                box(),
                ("bottom", "top"),
                ([0, 0, -1], [0, 0, 1]),
            ),
        )
        for base, faces, normals in cases:
            with self.subTest(faces=faces):
                document = compile_ir(
                    ModelIR(
                        root=ShellIR(
                            base=base,
                            thickness=2,
                            open_faces=FaceSetIR(faces),
                        ),
                        parameters=(),
                    ),
                    "Hollow",
                )
                queries = [
                    row for row in document["commands"]
                    if row["command"] == "model.faces"
                ]
                self.assertEqual(
                    [
                        query["bind"][f"$topology_face_name_{index}"]["where"]["plane_normal"]
                        for index, query in enumerate(queries, start=1)
                    ],
                    list(normals),
                )
                shell = next(
                    row for row in document["commands"]
                    if row["command"] == "solid.shell"
                )
                self.assertEqual(
                    shell["params"]["faces"],
                    [
                        "$topology_face_name_1",
                        "$topology_face_name_2",
                    ],
                )

    def test_shell_uses_same_face_query_vocabulary(self):
        document = compile_ir(
            ModelIR(
                root=ShellIR(
                    base=box(),
                    thickness=2,
                    open_faces=FaceSetIR(("left",)),
                ),
                parameters=(),
            ),
            "Case",
        )
        face = next(
            row for row in document["commands"]
            if row["command"] == "model.faces"
        )
        shell = next(
            row for row in document["commands"]
            if row["command"] == "solid.shell"
        )
        self.assertEqual(
            face["bind"]["$topology_face_name_1"]["where"]["plane_normal"],
            [-1, 0, 0],
        )
        self.assertEqual(
            shell["params"]["faces"],
            ["$topology_face_name_1"],
        )

    def test_invalid_second_chamfer_distance_fails_closed_in_backend(self):
        with self.assertRaisesRegex(ModelError, "chamfer distance2"):
            compile_ir(
                ModelIR(
                    root=ChamferIR(
                        base=box(),
                        distance=1,
                        distance2=-1,
                        edges=ParallelEdgeSetIR("Z"),
                    ),
                    parameters=(),
                ),
                "Body",
            )


if __name__ == "__main__":
    unittest.main()
