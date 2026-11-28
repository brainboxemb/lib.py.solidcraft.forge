"""OO sheet-metal authoring -> semantic IR contracts."""
import unittest

from scpf import Parameter, Rectangle2D, Sketch
from scpf.ir import SheetBaseIR, SheetFoldIR, SheetRuleIR, normalize_shape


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


if __name__ == "__main__":
    unittest.main()
