"""Native SolidCraft evidence for a Box TOP-attached rectangular pocket."""

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftSketchExpectation,
    SolidCraftTimelineExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="box-attached-rectangle-pocket",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(
            BodyEnvelope((-40.0, -25.0, 0.0), (40.0, 25.0, 12.0)),
        ),
        bounds_tolerance=0.01,
        named_bodies=(
            SolidCraftBodyExpectation(
                closed=True,
                volume_mm3=47000.0,
                volume_tolerance=0.5,
            ),
        ),
        sketch_count=1,
        sketches=(
            SolidCraftSketchExpectation(name="Pocket", status="solved"),
        ),
        timeline=(
            SolidCraftTimelineExpectation(
                "BoxFeature", check_error=False, check_warning=False,
            ),
            SolidCraftTimelineExpectation(
                "Sketch", name="Pocket", check_name=True,
                check_error=False, check_warning=False,
            ),
            SolidCraftTimelineExpectation(
                "ExtrudeFeature", name="Pocket", check_name=True,
                check_error=False, check_warning=False,
            ),
        ),
    ),
)
