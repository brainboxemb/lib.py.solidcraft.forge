"""Native SolidCraft evidence for the standalone rectangle extrusion."""

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftTimelineExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="rectangle-extrude",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(
            BodyEnvelope((-24.0, -14.0, 0.0), (24.0, 14.0, 8.0)),
        ),
        bounds_tolerance=0.01,
        named_bodies=(
            SolidCraftBodyExpectation(
                closed=True,
                volume_mm3=10752.0,
                volume_tolerance=0.1,
            ),
        ),
        timeline=(
            SolidCraftTimelineExpectation(
                "Sketch", name="Rectangle profile", check_name=True,
                check_error=False, check_warning=False,
            ),
            SolidCraftTimelineExpectation(
                "ExtrudeFeature", name="Extrude1", check_name=True,
                check_error=False, check_warning=False,
            ),
        ),
    ),
)
