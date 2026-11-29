"""OO sheet-metal authoring -> semantic IR contracts."""
import unittest

from scpf import Parameter, Rectangle2D, Sketch
from scpf.ir import (
    SheetBaseIR,
    SheetContourFlangeIR,
    SheetEdgeFlangeIR,
    SheetFoldIR,
    SheetHemIR,
    SheetPathFlangeIR,
    SheetPerforateIR,
    SheetRuleIR,
    SketchChainIR,
    normalize_shape,
)


class SheetMetalAuthoringIRTests(unittest.TestCase):
    def test_sheet_rule_and_fold_are_semantic_history(self):
        thickness = Parameter("sheet_thickness", 2)
        bend_radius = Parameter("sheet_radius", 2)
        angle = Parameter("sheet_angle", 90)
        with Sketch(name="Blank", plane="XY") as blank:
            Rectangle2D(80, 40)
        sheet = blank.sheet_metal(
            thickness=thickness,
            bend_radius=bend_radius,
            rule_name="Typed Sheet",
        )
        model = normalize_shape(
            sheet.fold(
                line=((20, -20), (20, 20)),
                angle=angle,
                fixed=(-30, 0, 0),
            )
        )
        self.assertIsInstance(model.root, SheetFoldIR)
        self.assertIsInstance(model.root.base, SheetBaseIR)
        self.assertIsInstance(model.root.base.rule, SheetRuleIR)
        self.assertEqual(
            {parameter.name for parameter in model.parameters},
            {"sheet_thickness", "sheet_radius", "sheet_angle"},
        )



    def test_sheet_continuation_family_is_typed_history(self):
        with Sketch(name="BlankFamily", plane="XY") as blank:
            Rectangle2D(80, 40)
        sheet = blank.sheet_metal(thickness=2, bend_radius=2)

        with Sketch(name="PathFamily", plane="XZ") as sketch:
            chain = sketch.chain(start=(40, 2))
            chain.line_to((40, 14))
            chain.line_to((52, 14))
            path = chain.finish()

        cases = (
            (sheet.flange(edges=((40, 0, 2),), height=12), SheetEdgeFlangeIR),
            (sheet.hem(edges=((40, 0, 2),), length=8), SheetHemIR),
            (sheet.path_flange(edge=(40, 0, 2), path=path), SheetPathFlangeIR),
            (sheet.perforate(diameter=4, pitch=8), SheetPerforateIR),
        )
        for authored, expected in cases:
            with self.subTest(expected=expected.__name__):
                root = normalize_shape(authored).root
                self.assertIsInstance(root, expected)
                self.assertIsInstance(root.base, SheetBaseIR)

    def test_open_chain_semantics_cover_contour_path_and_fold(self):
        with Sketch(name="ContourFamily", plane="XZ") as sketch:
            chain = sketch.chain(start=(0, 0))
            chain.line_to((35, 0))
            chain.line_to((35, 30))
            contour = chain.finish()
        contour_root = normalize_shape(
            contour.contour_flange(
                distance=50,
                thickness=2.5,
                bend_radius=2.5,
            )
        ).root
        self.assertIsInstance(contour_root, SheetContourFlangeIR)
        self.assertIsInstance(contour_root.contour, SketchChainIR)

        with Sketch(name="BlankFold", plane="XY") as blank:
            Rectangle2D(80, 40)
        sheet = blank.sheet_metal(thickness=2, bend_radius=2)
        with Sketch(name="FoldLineSemantic", plane="XY") as sketch:
            fold_line = sketch.line(start=(20, -20), end=(20, 20))
        fold_root = normalize_shape(sheet.fold(line=fold_line)).root
        self.assertIsInstance(fold_root, SheetFoldIR)
        self.assertIsInstance(fold_root.line, SketchChainIR)

if __name__ == "__main__":
    unittest.main()
