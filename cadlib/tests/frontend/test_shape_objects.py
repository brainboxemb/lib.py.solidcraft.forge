"""Typed frontend Shape-composition object contracts."""

import unittest
from dataclasses import FrozenInstanceError

from scpf import (
    Anchor,
    Axis,
    Box,
    Cylinder,
    Edges,
    Faces,
    FRONT,
    Hole,
    Parameter,
    Rectangle2D,
    Sketch,
)
from scpf.frontend.history import ExportedFeatureShape
from scpf.frontend.modifiers import ChamferShape, FilletShape, ShellShape
from scpf.frontend.operations import (
    BooleanShape,
    SolidTransformShape,
    TaperedBoxShape,
)
from scpf.frontend.patterns import (
    CircularPatternShape,
    RectangularPatternShape,
)
from scpf.frontend.placement import (
    AnchoredFeatureShape,
    PlacedBoxShape,
    PlacedShape,
    TranslationShape,
)
from scpf.frontend.presentation import (
    AppearanceAssignmentShape,
    MaterialAssignmentShape,
)
from scpf.frontend.sheet_metal import (
    SheetContourFlangeShape,
    SheetEdgeFlangeShape,
    SheetFoldShape,
    SheetHemShape,
    SheetPathFlangeShape,
    SheetPerforateShape,
)
from scpf.ir import (
    BooleanIR,
    ChamferIR,
    CircularPatternIR,
    FilletIR,
    RectangularPatternIR,
    SheetFoldIR,
    ShellIR,
    TranslationIR,
    normalize_shape,
)


class TypedShapeObjectTests(unittest.TestCase):
    def test_boolean_and_placement_methods_return_named_objects(self):
        plate = Box(80, 50, 12, anchor=Anchor.BOTTOM)
        bore = Cylinder(d=8, h=20).at(10, 0, 0)

        self.assertIsInstance(bore, PlacedShape)
        self.assertEqual(bore.point, (10, 0, 0))
        self.assertEqual(bore.source.diameter, 8)

        cut = plate - bore
        self.assertIsInstance(cut, BooleanShape)
        self.assertEqual(cut.operation, "cut")
        self.assertIs(cut.target, plate)
        self.assertIs(cut.tool, bore)

        moved = cut.move(x=5, y=-2, z=3)
        self.assertIsInstance(moved, TranslationShape)
        self.assertIs(moved.source, cut)
        self.assertEqual(moved.offset, (5, -2, 3))

        placed_box = plate.at(1, 2, 3, anchor=Anchor.BOTTOM)
        self.assertIsInstance(placed_box, PlacedBoxShape)
        self.assertIs(placed_box.source, plate)
        self.assertEqual(placed_box.point, (1, 2, 3))

    def test_modifier_pattern_and_presentation_methods_return_named_objects(self):
        plate = Box(80, 50, 12, anchor=Anchor.BOTTOM)

        fillet = plate.fillet(2, edges=Edges.VERTICAL)
        self.assertIsInstance(fillet, FilletShape)
        self.assertIs(fillet.source, plate)
        self.assertEqual(fillet.radius, 2)

        chamfer = plate.chamfer(1, distance2=2, edges=Edges.VERTICAL)
        self.assertIsInstance(chamfer, ChamferShape)
        self.assertEqual((chamfer.distance, chamfer.distance2), (1, 2))

        shell = plate.shell(2, open=Faces.TOP)
        self.assertIsInstance(shell, ShellShape)
        self.assertEqual(shell.open_faces, (Faces.TOP,))

        hole = Hole(d=5).at(0, 0, 12)
        cut = plate - hole
        rectangular = cut.rectangular_pattern(
            hole,
            count=3,
            spacing=15,
            direction=Axis.X,
        )
        self.assertIsInstance(rectangular, RectangularPatternShape)
        self.assertEqual(rectangular.features, (hole,))
        self.assertEqual(rectangular.count1, 3)

        circular = cut.circular_pattern(
            hole,
            count=6,
            axis=Axis.Z,
        )
        self.assertIsInstance(circular, CircularPatternShape)
        self.assertEqual(circular.features, (hole,))
        self.assertEqual(circular.count, 6)

        material = plate.with_material(
            "Test material",
            density_g_cm3=1.2,
            color="#112233",
        )
        self.assertIsInstance(material, MaterialAssignmentShape)
        self.assertIs(material.source, plate)
        self.assertEqual(material.density_g_cm3, 1.2)

        appearance = plate.with_appearance("#aabbcc")
        self.assertIsInstance(appearance, AppearanceAssignmentShape)
        self.assertEqual(appearance.color, "#AABBCC")

    def test_attachment_export_transform_and_taper_are_named_objects(self):
        plate = Box(80, 50, 12, anchor=Anchor.BOTTOM)
        hole = Hole(d=5).attach(
            plate,
            parent=Anchor.TOP,
            child=Anchor.BOTTOM,
            offset=(10, 0),
        )
        self.assertIsInstance(hole, AnchoredFeatureShape)
        self.assertIs(hole.target, plate)
        self.assertEqual(hole.offset, (10, 0))

        exported = (plate - hole).export_feature("mount_hole")
        self.assertIsInstance(exported, ExportedFeatureShape)
        self.assertEqual(exported.name, "mount_hole")

        transformed = plate.transform(translate=(1, 2, 3), axis=Axis.Z, angle=15)
        self.assertIsInstance(transformed, SolidTransformShape)
        self.assertEqual(transformed.translation, (1, 2, 3))
        self.assertEqual(transformed.axis, (0.0, 0.0, 1.0))

        tapered = plate.taper(from_z=4, inset=2)
        self.assertIsInstance(tapered, TaperedBoxShape)
        self.assertEqual((tapered.from_z, tapered.inset), (4, 2))

    def test_typed_domain_objects_own_their_construction_invariants(self):
        plate = Box(80, 50, 12, anchor=Anchor.BOTTOM)
        hole = Hole(d=5).at(0, 0, 12)
        cut = plate - hole

        with self.assertRaisesRegex(ValueError, "positive integer"):
            RectangularPatternShape(
                cut,
                hole,
                count=0,
                spacing=15,
            )
        with self.assertRaisesRegex(ValueError, "alignment"):
            CircularPatternShape(
                cut,
                hole,
                count=6,
                alignment="diagonal",
            )
        with self.assertRaises(ValueError):
            FilletShape(plate, 2, edges=FRONT)
        with self.assertRaisesRegex(ValueError, "flip requires distance2"):
            ChamferShape(plate, 1, flip=True)
        with self.assertRaisesRegex(ValueError, "non-empty sequence"):
            ShellShape(plate, 2, open=[])
        with self.assertRaisesRegex(ValueError, "material name"):
            MaterialAssignmentShape(
                plate,
                "",
                density_g_cm3=1.2,
            )
        with self.assertRaisesRegex(ValueError, "appearance color"):
            AppearanceAssignmentShape(plate, "red")
        with self.assertRaisesRegex(ValueError, "public Python identifier"):
            ExportedFeatureShape(plate, "_private")
        with self.assertRaisesRegex(ValueError, "non-zero translation"):
            SolidTransformShape(plate)
        with self.assertRaisesRegex(ValueError, "requires a Box"):
            TaperedBoxShape(
                Cylinder(d=8, h=20),
                from_z=4,
                inset=1,
            )
        with self.assertRaisesRegex(ValueError, "finite coordinates"):
            TranslationShape(plate, (float("nan"), 0, 0))

        with Sketch(name="DirectContour", plane="XZ") as sketch:
            chain = sketch.chain(start=(0, 0))
            chain.line_to((20, 0))
            contour = chain.finish()
        with self.assertRaisesRegex(ValueError, "distance"):
            SheetContourFlangeShape(
                contour,
                distance=0,
                thickness=2,
                bend_radius=2,
            )
        with Sketch(name="DirectBlank", plane="XY") as blank:
            Rectangle2D(80, 40)
        sheet = blank.sheet_metal(thickness=2, bend_radius=2)
        with self.assertRaisesRegex(ValueError, "edges"):
            SheetEdgeFlangeShape(sheet, edges=[], height=10)
        with self.assertRaisesRegex(ValueError, "pattern"):
            SheetPerforateShape(
                sheet,
                diameter=4,
                pitch=8,
                pattern="hex",
            )
        with self.assertRaisesRegex(ValueError, "finished open connected"):
            SheetPathFlangeShape(
                sheet,
                edge=(40, 0, 2),
                path=plate,
            )
        with self.assertRaisesRegex(ValueError, "exactly two points"):
            SheetFoldShape(sheet, line=((0, 0),))


    def test_modifier_selector_and_taper_authoring_validation(self):
        body = Box(80, 50, 8)

        for operation in ("fillet", "chamfer"):
            method = getattr(body, operation)
            for invalid in (FRONT, "vertical", [(0, 0)]):
                with self.subTest(operation=operation, invalid=invalid):
                    with self.assertRaises(ValueError):
                        method(2, edges=invalid)

        with self.assertRaisesRegex(TypeError, "flip must be True or False"):
            body.chamfer(1, distance2=2, flip="yes")
        with self.assertRaisesRegex(ValueError, "flip requires distance2"):
            body.chamfer(1, flip=True)
        with self.assertRaisesRegex(ValueError, "one or more Faces"):
            Edges.from_faces()

        for kwargs in (
            {"from_z": 0, "inset": 1.25},
            {"from_z": 20, "inset": 1.25},
            {"from_z": 2, "inset": 100},
            {"from_z": 2, "inset": 0},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    Box(159.70, 319.71, 14.50).taper(**kwargs)

    def test_sheet_history_methods_return_named_objects(self):
        with Sketch(name="Blank", plane="XY") as blank:
            Rectangle2D(80, 40)
        sheet = blank.sheet_metal(thickness=2, bend_radius=2)

        folded = sheet.fold(
            line=((20, -20), (20, 20)),
            fixed=(-30, 0, 0),
        )
        self.assertIsInstance(folded, SheetFoldShape)
        self.assertIs(folded.source, sheet)

        flange = sheet.flange(edges=((40, 0, 0),), height=12)
        self.assertIsInstance(flange, SheetEdgeFlangeShape)
        self.assertEqual(flange.height, 12)

        hem = sheet.hem(edges=((40, 0, 0),), length=8)
        self.assertIsInstance(hem, SheetHemShape)
        self.assertEqual(hem.length, 8)

        perforated = sheet.perforate(diameter=4, pitch=8)
        self.assertIsInstance(perforated, SheetPerforateShape)
        self.assertEqual((perforated.diameter, perforated.pitch), (4, 8))

    def test_sheet_authoring_validation_is_frontend_owned(self):
        with Sketch(name="BlankValidation", plane="XY") as blank:
            Rectangle2D(80, 40)

        for kwargs in (
            {"thickness": 0, "bend_radius": 2},
            {"thickness": 2, "bend_radius": 0},
            {"thickness": 2, "bend_radius": 2, "k_factor": 1},
            {"thickness": 2, "bend_radius": 2, "rule_name": ""},
        ):
            with self.subTest(sheet=kwargs):
                with self.assertRaises(ValueError):
                    blank.sheet_metal(**kwargs)

        sheet = blank.sheet_metal(thickness=2, bend_radius=2)

        invalid_edges = (
            [],
            [(0, 0)],
            [(0, 0, 0, 0)],
            [(True, 0, 0)],
            [(float("nan"), 0, 0)],
            [(Parameter("edge_x", 40), 0, 2)],
        )
        for edges in invalid_edges:
            with self.subTest(flange_edges=edges):
                with self.assertRaises(ValueError):
                    sheet.flange(edges=edges, height=10)
            with self.subTest(hem_edges=edges):
                with self.assertRaises(ValueError):
                    sheet.hem(edges=edges, length=10)

        for height in (0, -1, float("nan")):
            with self.subTest(height=height):
                with self.assertRaisesRegex(ValueError, "height"):
                    sheet.flange(edges=[(40, 0, 2)], height=height)
        for angle in (0, 180, -180, float("nan")):
            with self.subTest(angle=angle):
                with self.assertRaisesRegex(ValueError, "angle"):
                    sheet.flange(edges=[(40, 0, 2)], height=10, angle=angle)
        with self.assertRaisesRegex(ValueError, "height_from"):
            sheet.flange(edges=[(40, 0, 2)], height=10, height_from="middle")
        with self.assertRaisesRegex(ValueError, "position"):
            sheet.flange(edges=[(40, 0, 2)], height=10, position="center")
        with self.assertRaisesRegex(TypeError, "flip"):
            sheet.flange(edges=[(40, 0, 2)], height=10, flip="yes")

        for length in (0, -1, float("nan")):
            with self.subTest(length=length):
                with self.assertRaisesRegex(ValueError, "length"):
                    sheet.hem(edges=[(40, 0, 2)], length=length)
        for gap in (0, -1, float("nan")):
            with self.subTest(gap=gap):
                with self.assertRaisesRegex(ValueError, "gap"):
                    sheet.hem(edges=[(40, 0, 2)], length=10, gap=gap)
        with self.assertRaisesRegex(TypeError, "flip"):
            sheet.hem(edges=[(40, 0, 2)], length=10, flip="yes")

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
            with self.subTest(path_edge=edge):
                with self.assertRaises(ValueError):
                    sheet.path_flange(edge=edge, path=line_path)
        with self.assertRaisesRegex(ValueError, "finished open connected"):
            sheet.path_flange(edge=(40, 0, 2), path=Box(10, 10, 10))
        for radius in (0, -1, float("nan")):
            with self.subTest(radius=radius):
                with self.assertRaisesRegex(ValueError, "radius"):
                    sheet.path_flange(
                        edge=(40, 0, 2),
                        path=line_path,
                        radius=radius,
                    )

        for value, label in (
            (0, "diameter"),
            (-1, "diameter"),
            (0, "pitch"),
            (-1, "pitch"),
        ):
            kwargs = {"diameter": 5, "pitch": 8}
            kwargs[label] = value
            with self.subTest(perforate=kwargs):
                with self.assertRaises(ValueError):
                    sheet.perforate(**kwargs)
        with self.assertRaisesRegex(ValueError, "pattern"):
            sheet.perforate(diameter=5, pitch=8, pattern="hex")

        with Sketch(name="ContourValidation", plane="XZ") as sketch:
            chain = sketch.chain(start=(0, 0))
            chain.line_to((35, 0))
            chain.line_to((35, 30))
            contour = chain.finish()
        for distance in (0, -1, float("nan")):
            with self.subTest(contour_distance=distance):
                with self.assertRaisesRegex(ValueError, "distance"):
                    contour.contour_flange(
                        distance=distance,
                        thickness=2.5,
                        bend_radius=2.5,
                    )
        with self.assertRaisesRegex(ValueError, "bend_radius"):
            contour.contour_flange(
                distance=50,
                thickness=2.5,
                bend_radius=0,
            )
        with self.assertRaisesRegex(ValueError, "k_factor"):
            contour.contour_flange(
                distance=50,
                thickness=2.5,
                bend_radius=2.5,
                k_factor=1,
            )

        with Sketch(name="TooManyFoldLines", plane="XY") as sketch:
            chain = sketch.chain(start=(20, -20))
            chain.line_to((20, 0))
            chain.line_to((20, 20))
            fold_line = chain.finish()
        with self.assertRaisesRegex(ValueError, "exactly one straight line"):
            sheet.fold(line=fold_line)

    def test_kind_data_are_compatibility_snapshots_not_the_only_state(self):
        plate = Box(40, 30, 10)
        cut = plate - Cylinder(d=5, h=20)

        self.assertIsInstance(cut, BooleanShape)
        self.assertEqual(cut.kind, "difference")
        self.assertEqual(cut.data, (cut.target, cut.tool))

        # Prove semantic normalization reads the typed attributes first.
        object.__setattr__(cut, "data", ("legacy-snapshot-is-not-authoritative",))
        root = normalize_shape(cut).root
        self.assertIsInstance(root, BooleanIR)
        self.assertEqual(root.operation, "cut")

    def test_shape_methods_use_typed_state_after_snapshot_is_poisoned(self):
        plate = Box(80, 50, 12, anchor=Anchor.BOTTOM)
        hole = Hole(d=5).at(0, 0, 12)
        cut = plate - hole

        object.__setattr__(plate, "kind", "__snapshot__")
        object.__setattr__(plate, "data", ("unusable",))
        object.__setattr__(hole, "kind", "__snapshot__")
        object.__setattr__(hole, "data", ("unusable",))
        object.__setattr__(cut, "kind", "__snapshot__")
        object.__setattr__(cut, "data", ("unusable",))

        self.assertIsInstance(
            plate.transform(translate=(1, 0, 0)),
            SolidTransformShape,
        )
        self.assertIsInstance(plate.taper(from_z=4, inset=2), TaperedBoxShape)
        self.assertIsInstance(plate.fillet(2), FilletShape)
        self.assertIsInstance(plate.with_appearance("#112233"), AppearanceAssignmentShape)
        self.assertIsInstance(
            cut.rectangular_pattern(hole, count=3, spacing=15),
            RectangularPatternShape,
        )

        with Sketch(name="FoldLine", plane="XY") as fold_sketch:
            fold_line = fold_sketch.line(start=(-20, 0), end=(20, 0))
        object.__setattr__(fold_line, "kind", "__snapshot__")
        object.__setattr__(fold_line, "data", ("unusable",))

        with Sketch(name="BlankForTypedFacade", plane="XY") as blank:
            Rectangle2D(80, 40)
        sheet = blank.sheet_metal(thickness=2, bend_radius=2)
        folded = sheet.fold(line=fold_line)
        self.assertIsInstance(folded, SheetFoldShape)

    def test_typed_shape_state_is_immutable(self):
        cut = Box(20, 20, 10) - Cylinder(d=5, h=20)
        with self.assertRaises(FrozenInstanceError):
            cut.operation = "join"

    def test_typed_objects_map_directly_to_semantic_ir(self):
        plate = Box(80, 50, 12, anchor=Anchor.BOTTOM)
        primitive_cut = plate - Cylinder(d=5, h=20).at(0, 0, 0)
        hole = Hole(d=5).at(0, 0, 12)
        feature_cut = plate - hole

        cases = (
            (primitive_cut, BooleanIR),
            (primitive_cut.move(x=5), TranslationIR),
            (plate.fillet(2), FilletIR),
            (plate.chamfer(1), ChamferIR),
            (plate.shell(2), ShellIR),
            (
                feature_cut.rectangular_pattern(hole, count=3, spacing=15),
                RectangularPatternIR,
            ),
            (
                feature_cut.circular_pattern(hole, count=6),
                CircularPatternIR,
            ),
        )
        for authored, expected in cases:
            with self.subTest(authored=type(authored).__name__):
                self.assertIsInstance(normalize_shape(authored).root, expected)

        with Sketch(name="BlankForFold", plane="XY") as blank:
            Rectangle2D(80, 40)
        sheet = blank.sheet_metal(thickness=2, bend_radius=2)
        folded = sheet.fold(line=((20, -20), (20, 20)))
        self.assertIsInstance(normalize_shape(folded).root, SheetFoldIR)


if __name__ == "__main__":
    unittest.main()
