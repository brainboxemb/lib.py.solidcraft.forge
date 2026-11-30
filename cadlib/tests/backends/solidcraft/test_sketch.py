"""SolidCraft Sketch-graph lowering starts at semantic IR."""
import unittest

from scpf.backends.solidcraft import (
    _sketch_chain_geometry_commands,
    _solidcraft_profile_commands,
    _solidcraft_sketch_graph_commands,
)
from scpf.compiler import ModelError
from scpf.ir import (
    CircleProfileIR,
    EllipseProfileIR,
    PlaneIR,
    PolygonProfileIR,
    RoundedRectangleProfileIR,
    SketchChainIR,
    SketchChainSegmentIR,
    SketchEntityGraphIR,
    SketchEntityRefIR,
    SketchMirrorIR,
    SketchRectangularPatternIR,
    SketchIR,
    SlotProfileIR,
    TextEntityIR,
)


class SolidCraftSketchGraphLoweringTests(unittest.TestCase):
    def test_ellipse_profile_lowers_to_native_editable_ellipse(self):
        rows = _solidcraft_profile_commands(
            SketchIR(
                name="Ellipse",
                plane=PlaneIR("XY"),
                profiles=(EllipseProfileIR(50, 30, center=(5, -2)),),
            ),
            EllipseProfileIR(50, 30, center=(5, -2)),
            profile_index=1,
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["command"], "sketch.ellipse")
        self.assertEqual(
            rows[0]["params"],
            {
                "center": [5, -2],
                "major": [30.0, -2],
                "minor_radius": 15.0,
                "axes": False,
            },
        )

    def test_connected_line_arc_chain_uses_native_connected_geometry(self):
        chain = SketchChainIR(
            name="Connected",
            plane=PlaneIR("XY"),
            segments=(
                SketchChainSegmentIR("line", (0, 0), (20, 0)),
                SketchChainSegmentIR(
                    "arc_center_point",
                    (20, 0),
                    (0, 0),
                    center=(10, 0),
                    clockwise=False,
                ),
            ),
            closed=True,
        )
        rows = _solidcraft_sketch_graph_commands(
            SketchEntityGraphIR(entities=(chain,))
        )
        self.assertEqual(
            [row["command"] for row in rows],
            ["sketch.line", "sketch.arc.center_point"],
        )
        self.assertTrue(all(row["params"]["connect"] for row in rows))

    def test_open_line_tangent_chain_uses_previous_line_identity(self):
        chain = SketchChainIR(
            name="FoldPath",
            plane=PlaneIR("XY"),
            segments=(
                SketchChainSegmentIR("line", (0, 0), (20, 0)),
                SketchChainSegmentIR("arc_tangent", (20, 0), (30, 10)),
            ),
            closed=False,
        )
        rows, binding = _sketch_chain_geometry_commands(chain)
        self.assertIsNone(binding)
        self.assertEqual(
            [row["command"] for row in rows],
            ["sketch.line", "sketch.arc.tangent"],
        )
        self.assertEqual(rows[0]["params"]["ids"], ["l1"])
        self.assertEqual(rows[1]["params"]["start"], "l1.end")
        self.assertEqual(rows[1]["params"]["curve"], "l1")

    def test_text_pattern_and_mirror_use_backend_local_curve_bindings(self):
        graph = SketchEntityGraphIR(
            entities=(
                CircleProfileIR(diameter=6),
                TextEntityIR(
                    text="A",
                    height=8,
                    font="Arial",
                    position=(5, -3),
                ),
            ),
            operations=(
                SketchRectangularPatternIR(
                    source=SketchEntityRefIR("entity", 0),
                    count=3,
                    spacing=14,
                    direction=(1.0, 0.0),
                ),
                SketchMirrorIR(
                    source=SketchEntityRefIR("operation", 0),
                    axis="y",
                ),
            ),
        )
        rows = _solidcraft_sketch_graph_commands(graph)
        names = [row["command"] for row in rows]
        self.assertIn("sketch.circle.center", names)
        self.assertIn("sketch.text", names)
        self.assertIn("sketch.pattern.rectangular", names)
        self.assertIn("sketch.mirror", names)

        pattern = next(
            row for row in rows
            if row["command"] == "sketch.pattern.rectangular"
        )
        self.assertEqual(
            pattern["params"]["entities"],
            "$sketch_1_profile_1",
        )
        self.assertEqual(
            pattern["bind"]["$sketch_1_operation_1"]["prepend"],
            "$sketch_1_profile_1",
        )

        mirror = next(
            row for row in rows
            if row["command"] == "sketch.mirror"
        )
        self.assertEqual(
            mirror["params"]["entities"],
            "$sketch_1_operation_1",
        )
        self.assertEqual(mirror["params"]["line"], "y")

    def test_pattern_over_connected_profile_fails_closed(self):
        chain = SketchChainIR(
            name="Connected",
            plane=PlaneIR("XY"),
            segments=(
                SketchChainSegmentIR("line", (0, 0), (20, 0)),
                SketchChainSegmentIR("line", (20, 0), (20, 10)),
                SketchChainSegmentIR("line", (20, 10), (0, 10)),
                SketchChainSegmentIR("line", (0, 10), (0, 0)),
            ),
            closed=True,
        )
        graph = SketchEntityGraphIR(
            entities=(chain,),
            operations=(
                SketchRectangularPatternIR(
                    source=SketchEntityRefIR("entity", 0),
                    count=2,
                    spacing=25,
                    direction=(1.0, 0.0),
                ),
            ),
        )
        with self.assertRaisesRegex(
            ModelError,
            "does not yet support connected profiles",
        ):
            _solidcraft_sketch_graph_commands(graph)



    def test_native_slot_profile_family_has_one_backend_spelling_per_construction(self):
        cases = (
            (
                SlotProfileIR(
                    "center_to_center",
                    ((-12, 0), (12, 0)),
                    6,
                ),
                "sketch.slot.center_to_center",
            ),
            (
                SlotProfileIR(
                    "overall",
                    ((-15, 0), (15, 0)),
                    6,
                ),
                "sketch.slot.overall",
            ),
            (
                SlotProfileIR(
                    "center_point",
                    ((0, 0), (12, 0)),
                    6,
                ),
                "sketch.slot.center_point",
            ),
            (
                SlotProfileIR(
                    "arc_three_point",
                    ((-12, 0), (0, 8), (12, 0)),
                    6,
                ),
                "sketch.slot.arc_three_point",
            ),
            (
                SlotProfileIR(
                    "arc_center_sweep",
                    ((0, 0), (12, 0)),
                    6,
                    sweep=120,
                ),
                "sketch.slot.arc_center",
            ),
            (
                SlotProfileIR(
                    "arc_center_end",
                    ((0, 0), (12, 0), (0, 12)),
                    6,
                ),
                "sketch.slot.arc_center",
            ),
        )
        for profile, expected in cases:
            with self.subTest(construction=profile.construction):
                sketch = SketchIR(
                    name="Slot",
                    plane=PlaneIR("XY"),
                    profiles=(profile,),
                )
                rows = _solidcraft_profile_commands(
                    sketch,
                    profile,
                    profile_index=1,
                )
                self.assertIn(
                    expected,
                    [row["command"] for row in rows],
                )

    def test_rounded_rectangle_and_profile_offsets_lower_natively(self):
        rounded = RoundedRectangleProfileIR(
            20,
            12,
            2,
            center=(5, -3),
        )
        sketch = SketchIR(
            name="Rounded",
            plane=PlaneIR("XY"),
            profiles=(rounded,),
        )
        rows = _solidcraft_profile_commands(
            sketch,
            rounded,
            profile_index=1,
        )
        self.assertIn(
            "sketch.rectangle.rounded",
            [row["command"] for row in rows],
        )
        rounded_row = next(
            row for row in rows
            if row["command"] == "sketch.rectangle.rounded"
        )
        self.assertEqual(rounded_row["params"]["p0"], [-5, -9])
        self.assertEqual(rounded_row["params"]["p1"], [15, 3])
        self.assertEqual(rounded_row["params"]["radius"], 2)

        polygon = PolygonProfileIR(
            points=((-10, -5), (10, -5), (10, 5), (-10, 5)),
        )
        polygon_sketch = SketchIR(
            name="Polygon",
            plane=PlaneIR("XY"),
            profiles=(polygon,),
        )
        polygon_rows = _solidcraft_profile_commands(
            polygon_sketch,
            polygon,
            profile_index=1,
            origin_offset=(6, 2),
        )
        line = next(
            row for row in polygon_rows
            if row["command"] == "sketch.line"
        )
        self.assertEqual(line["params"]["points"][0], [-4, -3])

if __name__ == "__main__":
    unittest.main()
