"""Public sheet-metal authoring validation belongs to the frontend."""
import unittest

from scpf import Box, Parameter, Rectangle2D, Sketch


def sheet():
    with Sketch(name="Blank", plane="XY") as blank:
        Rectangle2D(80, 40)
    return blank.sheet_metal(thickness=2, bend_radius=2)


class SheetMetalFrontendValidationTests(unittest.TestCase):
    def test_sheet_base_and_fold_validate_authored_contract(self):
        with Sketch(name="Blank", plane="XY") as blank:
            Rectangle2D(80, 40)

        cases = (
            ("thickness", dict(thickness=0, bend_radius=2)),
            ("bend_radius", dict(thickness=2, bend_radius=0)),
            ("k_factor", dict(thickness=2, bend_radius=2, k_factor=1)),
            ("rule_name", dict(thickness=2, bend_radius=2, rule_name="")),
        )
        for message, kwargs in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    blank.sheet_metal(**kwargs)

        body = sheet()
        invalid_folds = (
            ("exactly two", dict(line=((0, 0),), angle=90)),
            ("different", dict(line=((0, 0), (0, 0)), angle=90)),
            ("angle", dict(line=((0, -10), (0, 10)), angle=0)),
            (
                "position",
                dict(line=((0, -10), (0, 10)), position="outside"),
            ),
            (
                "fixed numbers",
                dict(
                    line=(
                        (Parameter("fold_x", 20), -10),
                        (20, 10),
                    )
                ),
            ),
        )
        for message, kwargs in invalid_folds:
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    body.fold(**kwargs)

        with Sketch(name="Too many lines", plane="XY") as sketch:
            chain = sketch.chain(start=(20, -20))
            chain.line_to((20, 0))
            chain.line_to((20, 20))
            fold_line = chain.finish()
        with self.assertRaisesRegex(
            ValueError,
            "exactly one straight line",
        ):
            body.fold(line=fold_line)

    def test_edge_flange_validates_fixed_geometry_and_options(self):
        body = sheet()
        invalid_edges = (
            [],
            [(0, 0)],
            [(0, 0, 0, 0)],
            [(True, 0, 0)],
            [(float("nan"), 0, 0)],
            [(Parameter("edge_x", 40), 0, 2)],
        )
        for edges in invalid_edges:
            with self.subTest(edges=edges):
                with self.assertRaises(ValueError):
                    body.flange(edges=edges, height=10)

        for height in (0, -1, float("nan")):
            with self.subTest(height=height):
                with self.assertRaisesRegex(ValueError, "height"):
                    body.flange(edges=[(40, 0, 2)], height=height)

        for angle in (0, 180, -180, float("nan")):
            with self.subTest(angle=angle):
                with self.assertRaisesRegex(ValueError, "angle"):
                    body.flange(
                        edges=[(40, 0, 2)],
                        height=10,
                        angle=angle,
                    )

        for field, value in (
            ("height_from", "middle"),
            ("position", "center"),
        ):
            with self.subTest(field=field):
                kwargs = {field: value}
                with self.assertRaisesRegex(ValueError, field):
                    body.flange(
                        edges=[(40, 0, 2)],
                        height=10,
                        **kwargs,
                    )
        with self.assertRaisesRegex(TypeError, "flip"):
            body.flange(edges=[(40, 0, 2)], height=10, flip="yes")

    def test_hem_perforate_and_path_validate_authored_contract(self):
        body = sheet()
        invalid_edges = (
            [],
            [(0, 0)],
            [(0, 0, 0, 0)],
            [(True, 0, 0)],
            [(float("nan"), 0, 0)],
            [(Parameter("edge_x", 40), 0, 2)],
        )
        for edges in invalid_edges:
            with self.subTest(operation="hem", edges=edges):
                with self.assertRaises(ValueError):
                    body.hem(edges=edges, length=10)

        for length in (0, -1, float("nan")):
            with self.subTest(length=length):
                with self.assertRaisesRegex(ValueError, "length"):
                    body.hem(edges=[(40, 0, 2)], length=length)
        for gap in (0, -1, float("nan")):
            with self.subTest(gap=gap):
                with self.assertRaisesRegex(ValueError, "gap"):
                    body.hem(edges=[(40, 0, 2)], length=10, gap=gap)
        with self.assertRaisesRegex(TypeError, "flip"):
            body.hem(edges=[(40, 0, 2)], length=10, flip="yes")

        for field in ("diameter", "pitch", "margin"):
            for value in (0, -1, float("nan")):
                with self.subTest(field=field, value=value):
                    kwargs = {"diameter": 5, "pitch": 8}
                    kwargs[field] = value
                    if field == "margin":
                        kwargs.update(diameter=5, pitch=8)
                    with self.assertRaisesRegex(ValueError, field):
                        body.perforate(**kwargs)
        with self.assertRaisesRegex(ValueError, "pattern"):
            body.perforate(diameter=5, pitch=8, pattern="hex")

        with Sketch(name="LinePath", plane="XZ") as sketch:
            chain = sketch.chain(start=(40, 2))
            chain.line_to((40, 14))
            line_path = chain.finish()
        for edge in (
            (0, 0),
            (0, 0, 0, 0),
            (True, 0, 0),
            (float("nan"), 0, 0),
            (Parameter("edge_x", 40), 0, 2),
        ):
            with self.subTest(edge=edge):
                with self.assertRaises(ValueError):
                    body.path_flange(edge=edge, path=line_path)

        with self.assertRaisesRegex(ValueError, "finished open connected"):
            body.path_flange(edge=(40, 0, 2), path=Box(10, 10, 10))
        with Sketch(name="ArcPath", plane="XZ") as sketch:
            chain = sketch.chain(start=(40, 2))
            chain.line_to((40, 10))
            chain.tangent_arc_to((45, 15))
            arc_path = chain.finish()
        with self.assertRaisesRegex(ValueError, "line-only"):
            body.path_flange(edge=(40, 0, 2), path=arc_path)
        for radius in (0, -1, float("nan")):
            with self.subTest(radius=radius):
                with self.assertRaisesRegex(ValueError, "radius"):
                    body.path_flange(
                        edge=(40, 0, 2),
                        path=line_path,
                        radius=radius,
                    )

    def test_contour_flange_validates_open_chain_and_rule(self):
        with Sketch(name="Contour", plane="XZ") as sketch:
            chain = sketch.chain(start=(0, 0))
            chain.line_to((35, 0))
            chain.line_to((35, 30))
            contour = chain.finish()

        for field in ("distance", "thickness"):
            for value in (0, -1, float("nan")):
                with self.subTest(field=field, value=value):
                    kwargs = dict(
                        distance=50,
                        thickness=2.5,
                        bend_radius=2.5,
                    )
                    kwargs[field] = value
                    with self.assertRaisesRegex(ValueError, field):
                        contour.contour_flange(**kwargs)

        cases = (
            ("bend_radius", dict(bend_radius=0)),
            ("k_factor", dict(k_factor=1)),
            ("rule_name", dict(rule_name="")),
        )
        for message, override in cases:
            kwargs = dict(distance=50, thickness=2.5, bend_radius=2.5)
            kwargs.update(override)
            with self.subTest(message=message):
                with self.assertRaisesRegex(ValueError, message):
                    contour.contour_flange(**kwargs)

        with self.assertRaisesRegex(TypeError, "flip"):
            contour.contour_flange(
                distance=50,
                thickness=2.5,
                bend_radius=2.5,
                flip="yes",
            )
        with self.assertRaisesRegex(TypeError, "reverse"):
            contour.contour_flange(
                distance=50,
                thickness=2.5,
                bend_radius=2.5,
                reverse="yes",
            )
        with self.assertRaisesRegex(
            ValueError,
            "open connected Sketch chain",
        ):
            Box(10, 10, 10).contour_flange(
                distance=50,
                thickness=2.5,
                bend_radius=2.5,
            )


if __name__ == "__main__":
    unittest.main()
