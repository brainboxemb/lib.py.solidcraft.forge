"""OO sheet-metal authoring -> semantic IR contracts."""
import unittest

from scpf import Hole, Parameter, Rectangle2D, Sketch
from scpf.ir import (
    BoxIR,
    HoleIR,
    PlacementIR,
    PlaneIR,
    SheetBaseIR,
    SheetBodyIR,
    SheetContourFlangeIR,
    SheetEdgeFlangeIR,
    SheetFoldIR,
    SheetFeatureIR,
    SheetHemIR,
    SheetPathFlangeIR,
    SheetPerforateIR,
    SheetRuleIR,
    SketchChainIR,
    SketchChainSegmentIR,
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


    def test_sheet_continuations_require_semantic_sheet_material(self):
        ordinary = PlacementIR(
            primitive=BoxIR(80, 40, 2),
            point=(0, 0, 0),
            anchor=(0, 0, -1),
            explicit=False,
        )
        path = SketchChainIR(
            name="PathValidation",
            plane=PlaneIR("XZ"),
            segments=(
                SketchChainSegmentIR(
                    "line",
                    (40, 2),
                    (40, 14),
                ),
            ),
            closed=False,
        )
        factories = (
            lambda: SheetFoldIR(
                base=ordinary,
                line=((20, -20, 0), (20, 20, 0)),
                angle=90,
            ),
            lambda: SheetEdgeFlangeIR(
                base=ordinary,
                edges=((40, 0, 2),),
                height=10,
            ),
            lambda: SheetHemIR(
                base=ordinary,
                edges=((40, 0, 2),),
                length=10,
            ),
            lambda: SheetPathFlangeIR(
                base=ordinary,
                edge=(40, 0, 2),
                path=path,
            ),
            lambda: SheetPerforateIR(
                base=ordinary,
                diameter=5,
                pitch=8,
            ),
        )
        for factory in factories:
            with self.subTest(factory=factory):
                with self.assertRaisesRegex(ValueError, "SheetBodyIR"):
                    factory()

    def test_sheet_history_can_chain_only_through_sheet_body_results(self):
        with Sketch(name="ChainedBlank", plane="XY") as blank:
            Rectangle2D(80, 40)
        base = normalize_shape(
            blank.sheet_metal(thickness=2, bend_radius=2)
        ).root
        self.assertIsInstance(base, SheetBodyIR)

        edge = SheetEdgeFlangeIR(
            base=base,
            edges=((40, 0, 2),),
            height=12,
        )
        hem = SheetHemIR(
            base=edge,
            edges=((40, 0, 2),),
            length=8,
        )
        perforated = SheetPerforateIR(
            base=hem,
            diameter=4,
            pitch=8,
        )
        path = SketchChainIR(
            name="ChainedPath",
            plane=PlaneIR("XZ"),
            segments=(
                SketchChainSegmentIR(
                    "line",
                    (40, 2),
                    (40, 14),
                ),
            ),
            closed=False,
        )
        path_flange = SheetPathFlangeIR(
            base=perforated,
            edge=(40, 0, 2),
            path=path,
        )
        folded = SheetFoldIR(
            base=path_flange,
            line=((20, -20, 0), (20, 20, 0)),
            angle=90,
        )
        for node in (edge, hem, perforated, path_flange, folded):
            with self.subTest(node=type(node).__name__):
                self.assertIsInstance(node, SheetBodyIR)

    def test_general_body_features_can_still_target_sheet_material(self):
        with Sketch(name="DrilledBlank", plane="XY") as blank:
            Rectangle2D(80, 40)
        sheet = blank.sheet_metal(thickness=2, bend_radius=2)
        model = normalize_shape(
            sheet + Hole(
                d=5,
                direction=(0, 0, -1),
            ).at(0, 0, 2)
        )
        self.assertIsInstance(model.root, SheetFeatureIR)
        self.assertIsInstance(model.root.feature, HoleIR)
        self.assertIsInstance(model.root.feature.target, SheetBodyIR)
        self.assertIsInstance(model.root, SheetBodyIR)

    def test_sheet_feature_history_can_continue_into_fold(self):
        with Sketch(name="DrilledFoldBlank", plane="XY") as blank:
            Rectangle2D(80, 40)
        sheet = blank.sheet_metal(thickness=2, bend_radius=2)
        drilled = sheet + Hole(
            d=6,
            direction=(0, 0, -1),
        ).at(-20, 0, 2)

        root = normalize_shape(
            drilled.fold(
                line=((20, -20), (20, 20)),
                angle=90,
                fixed=(-30, 0, 0),
            )
        ).root
        self.assertIsInstance(root, SheetFoldIR)
        self.assertIsInstance(root.base, SheetFeatureIR)
        self.assertIsInstance(root.base.feature, HoleIR)

if __name__ == "__main__":
    unittest.main()
