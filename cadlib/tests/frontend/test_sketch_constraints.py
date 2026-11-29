"""Public Sketch constraint authoring ownership and validation."""

import unittest

from scpf import Circle2D, Parameter, Polygon2D, Sketch


class SketchConstraintFrontendTests(unittest.TestCase):
    def test_polygon_segments_are_sketch_owned_constraint_handles(self):
        width = Parameter("width", 40)
        with Sketch(name="Plate", plane="XY") as sketch:
            outline = Polygon2D(
                ((0, 0), (0, 20), (40, 20), (40, 0)),
                plane="XY",
            )
            left = sketch.segment(outline, 0)
            top = sketch.segment(outline, 1)
            self.assertIs(sketch.vertical(left), left)
            self.assertIs(sketch.horizontal(top), top)
            self.assertIs(sketch.length(top, width), top)

        self.assertIs(left.sketch, sketch)
        self.assertIs(left.profile, outline)
        self.assertEqual(left.index, 0)

    def test_segment_handles_cannot_cross_sketch_owners(self):
        with Sketch(name="First", plane="XY") as first:
            outline = Polygon2D(
                ((0, 0), (10, 0), (10, 10), (0, 10)),
                plane="XY",
            )
            segment = first.segment(outline, 0)

        with Sketch(name="Second", plane="XY") as second:
            Polygon2D(
                ((0, 0), (5, 0), (5, 5), (0, 5)),
                plane="XY",
            )
            with self.assertRaisesRegex(ValueError, "another Sketch"):
                second.horizontal(segment)

    def test_first_slice_rejects_non_polygon_and_invalid_segment_state(self):
        with Sketch(name="Invalid", plane="XY") as sketch:
            circle = Circle2D(d=10)
            with self.assertRaisesRegex(ValueError, "Polygon2D"):
                sketch.segment(circle, 0)

            outline = Polygon2D(
                ((0, 0), (10, 0), (10, 10), (0, 10)),
                plane="XY",
            )
            with self.assertRaisesRegex(ValueError, "outside"):
                sketch.segment(outline, 4)

            segment = sketch.segment(outline, 0)
            sketch.horizontal(segment)
            with self.assertRaisesRegex(ValueError, "orientation constraint"):
                sketch.vertical(segment)

            sketch.length(segment, 10)
            with self.assertRaisesRegex(ValueError, "driving length"):
                sketch.length(segment, 12)

            other = sketch.segment(outline, 1)
            for value in (0, -1):
                with self.subTest(value=value):
                    with self.assertRaisesRegex(ValueError, "positive"):
                        sketch.length(other, value)


if __name__ == "__main__":
    unittest.main()
