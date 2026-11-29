"""Model-specific declarative verification for anchored-holes."""

from pathlib import Path

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftSavedDesign,
    SolidCraftTimelineExpectation,
    SolidCraftVerification,
)


HERE = Path(__file__).resolve().parent


VERIFICATION = SolidCraftVerification(
    verification_id="anchored-holes",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(
            BodyEnvelope((0.0, 0.0, 0.0), (100.0, 60.0, 10.0)),
        ),
        bounds_tolerance=0.001,
        named_bodies=(
            SolidCraftBodyExpectation(
                volume_mm3=58994.69035085127,
                volume_tolerance=0.5,
                face_type_counts={"cylinder": 2},
            ),
        ),
        timeline=(
            SolidCraftTimelineExpectation(
                "Sketch", name="Base", check_name=True,
                check_error=False,
            ),
            SolidCraftTimelineExpectation(
                "ExtrudeFeature", check_error=False,
            ),
            SolidCraftTimelineExpectation(
                "Sketch", name="Hole", check_name=True,
                check_error=False,
            ),
            SolidCraftTimelineExpectation(
                "ExtrudeFeature", name="Hole", check_name=True,
                check_error=False,
            ),
            SolidCraftTimelineExpectation(
                "RectangularPatternFeature",
                name="RectangularPattern1",
                check_name=True,
                check_error=False,
            ),
        ),
    ),
    saved_designs=(
        SolidCraftSavedDesign(
            id="thickness_20",
            command_path=HERE / "change_thickness.json",
            expectation=SolidCraftModelExpectation(
                body_count=1,
                body_envelopes=(
                    BodyEnvelope((0.0, 0.0, 0.0), (100.0, 60.0, 20.0)),
                ),
                bounds_tolerance=0.001,
                parameters={
                    "width": 100.0,
                    "depth": 60.0,
                    "thickness": 20.0,
                    "spacing": 40.0,
                },
                named_bodies=(
                    SolidCraftBodyExpectation(
                        volume_mm3=117989.38070170254,
                        volume_tolerance=0.5,
                        face_type_counts={"cylinder": 2},
                    ),
                ),
                timeline=(
                    SolidCraftTimelineExpectation(
                        "Sketch", name="Base", check_name=True,
                        check_error=False,
                    ),
                    SolidCraftTimelineExpectation(
                        "ExtrudeFeature", check_error=False,
                    ),
                    SolidCraftTimelineExpectation(
                        "Sketch", name="Hole", check_name=True,
                        check_error=False,
                    ),
                    SolidCraftTimelineExpectation(
                        "ExtrudeFeature", name="Hole", check_name=True,
                        check_error=False,
                    ),
                    SolidCraftTimelineExpectation(
                        "RectangularPatternFeature",
                        name="RectangularPattern1",
                        check_name=True,
                        check_error=False,
                    ),
                ),
            ),
        ),
    ),
)
