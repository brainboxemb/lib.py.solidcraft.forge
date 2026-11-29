"""SolidCraft Sketch-graph lowering starts at semantic IR."""
import unittest

from scpf.backends.solidcraft import (
    _sketch_chain_geometry_commands,
    _solidcraft_sketch_graph_commands,
)
from scpf.compiler import ModelError
from scpf.ir import (
    CircleProfileIR,
    PlaneIR,
    SketchChainIR,
    SketchChainSegmentIR,
    SketchEntityGraphIR,
    SketchEntityRefIR,
    SketchMirrorIR,
    SketchRectangularPatternIR,
    TextEntityIR,
)


class SolidCraftSketchGraphLoweringTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
