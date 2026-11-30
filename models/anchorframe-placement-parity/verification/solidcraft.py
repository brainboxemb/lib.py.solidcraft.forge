"""Native parity expectations for AnchorFrame and explicit Placement variants."""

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
    BodyEnvelope((-71.0, -43.0, 50.0), (-61.0, -37.0, 70.0)),
    BodyEnvelope((-76.0, -43.0, -5.0), (-56.0, -37.0, 5.0)),
    BodyEnvelope((-76.0, 37.0, 55.0), (-56.0, 43.0, 65.0)),
    BodyEnvelope((-71.0, 37.0, -10.0), (-61.0, 43.0, 10.0)),
    BodyEnvelope((56.0, -43.0, 55.0), (76.0, -37.0, 65.0)),
    BodyEnvelope((61.0, -43.0, -10.0), (71.0, -37.0, 10.0)),
    BodyEnvelope((61.0, 37.0, 50.0), (71.0, 43.0, 70.0)),
    BodyEnvelope((56.0, 37.0, -5.0), (76.0, 43.0, 5.0)),
)

RESIZED_BODIES = (
    BodyEnvelope((-86.0, -50.0, 0.0), (-74.0, 50.0, 80.0)),
    BodyEnvelope((74.0, -50.0, 0.0), (86.0, 50.0, 80.0)),
    BodyEnvelope((-91.0, -53.0, 70.0), (-81.0, -47.0, 90.0)),
    BodyEnvelope((-96.0, -53.0, -5.0), (-76.0, -47.0, 5.0)),
    BodyEnvelope((-96.0, 47.0, 75.0), (-76.0, 53.0, 85.0)),
    BodyEnvelope((-91.0, 47.0, -10.0), (-81.0, 53.0, 10.0)),
    BodyEnvelope((76.0, -53.0, 75.0), (96.0, -47.0, 85.0)),
    BodyEnvelope((81.0, -53.0, -10.0), (91.0, -47.0, 10.0)),
    BodyEnvelope((81.0, 47.0, 70.0), (91.0, 53.0, 90.0)),
    BodyEnvelope((76.0, 47.0, -5.0), (96.0, 53.0, 5.0)),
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
