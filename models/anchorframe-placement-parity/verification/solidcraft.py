"""Native parity expectations for retained A/B AnchorFrames and Placement."""

from __future__ import annotations

from pathlib import Path

from cad_verification import (
    BodyEnvelope,
    SolidCraftInspection,
    SolidCraftInspectionCheck,
    SolidCraftInspectionSelect,
    SolidCraftModelExpectation,
    SolidCraftSavedDesign,
    SolidCraftVerification,
)


HERE = Path(__file__).resolve().parent


BASELINE_BODIES = (
    BodyEnvelope((-66.0, -40.0, 0.0), (-54.0, 40.0, 60.0)),
    BodyEnvelope((54.0, -40.0, 0.0), (66.0, 40.0, 60.0)),
    BodyEnvelope((-86.0, -50.0, 66.0), (-66.0, -40.0, 72.0)),
    BodyEnvelope((-72.0, -50.0, -14.0), (-66.0, -40.0, 6.0)),
    BodyEnvelope((-66.0, 30.0, 48.0), (-46.0, 40.0, 54.0)),
    BodyEnvelope((-66.0, 30.0, -6.0), (-60.0, 40.0, 14.0)),
    BodyEnvelope((66.0, -50.0, 54.0), (72.0, -40.0, 74.0)),
    BodyEnvelope((66.0, -50.0, -12.0), (86.0, -40.0, -6.0)),
    BodyEnvelope((60.0, 30.0, 46.0), (66.0, 40.0, 66.0)),
    BodyEnvelope((46.0, 30.0, 6.0), (66.0, 40.0, 12.0)),
)

RESIZED_BODIES = (
    BodyEnvelope((-86.0, -50.0, 0.0), (-74.0, 50.0, 80.0)),
    BodyEnvelope((74.0, -50.0, 0.0), (86.0, 50.0, 80.0)),
    BodyEnvelope((-106.0, -60.0, 86.0), (-86.0, -50.0, 92.0)),
    BodyEnvelope((-92.0, -60.0, -14.0), (-86.0, -50.0, 6.0)),
    BodyEnvelope((-86.0, 40.0, 68.0), (-66.0, 50.0, 74.0)),
    BodyEnvelope((-86.0, 40.0, -6.0), (-80.0, 50.0, 14.0)),
    BodyEnvelope((86.0, -60.0, 74.0), (92.0, -50.0, 94.0)),
    BodyEnvelope((86.0, -60.0, -12.0), (106.0, -50.0, -6.0)),
    BodyEnvelope((80.0, 40.0, 66.0), (86.0, 50.0, 86.0)),
    BodyEnvelope((66.0, 40.0, 6.0), (86.0, 50.0, 12.0)),
)


VERIFICATION = SolidCraftVerification(
    verification_id="anchorframe-placement-parity",
    baseline=SolidCraftModelExpectation(
        body_count=10,
        body_envelopes=BASELINE_BODIES,
        bounds_tolerance=0.001,
        parameters={
            "opening_width": 120.0,
            "board_depth": 80.0,
            "board_height": 60.0,
        },
    ),
    saved_designs=(
        SolidCraftSavedDesign(
            id="size_160x100x80",
            command_path=HERE / "change_size.json",
            expectation=SolidCraftModelExpectation(
                body_count=10,
                body_envelopes=RESIZED_BODIES,
                bounds_tolerance=0.001,
                parameters={
                    "opening_width": 160.0,
                    "board_depth": 100.0,
                    "board_height": 80.0,
                },
            ),
        ),
    ),
    inspections=(
        SolidCraftInspection(
            id="hierarchy",
            command_path=HERE / "inspect_bom.json",
            checks=(
                SolidCraftInspectionCheck(
                    id="top_group_count",
                    path=(
                        0,
                        "rows",
                        SolidCraftInspectionSelect(
                            "definition",
                            "CornerBrackets",
                        ),
                        "count",
                    ),
                    expected=1,
                ),
                SolidCraftInspectionCheck(
                    id="flat_bracket_count",
                    path=(
                        1,
                        "rows",
                        SolidCraftInspectionSelect(
                            "definition",
                            "Bracket",
                        ),
                        "count",
                    ),
                    expected=8,
                ),
                SolidCraftInspectionCheck(
                    id="group_occurrence_count",
                    path=(
                        2,
                        "components",
                        SolidCraftInspectionSelect(
                            "name",
                            "CornerBrackets",
                        ),
                        "occurrences",
                    ),
                    count=1,
                ),
                SolidCraftInspectionCheck(
                    id="group_ungrounded",
                    path=(
                        2,
                        "components",
                        SolidCraftInspectionSelect(
                            "name",
                            "CornerBrackets",
                        ),
                        "occurrences",
                        0,
                        "grounded",
                    ),
                    expected=False,
                ),
            ),
        ),
    ),
)
