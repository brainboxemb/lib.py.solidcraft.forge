"""Native SolidCraft evidence for equal-distance vertical-edge chamfer."""

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftTimelineExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="vertical-edge-chamfer",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(
            BodyEnvelope((-30.0, -20.0, 0.0), (30.0, 20.0, 12.0)),
        ),
        bounds_tolerance=0.01,
        named_bodies=(
            SolidCraftBodyExpectation(
                closed=True,
                volume_mm3=28704.0,
                volume_tolerance=0.5,
            ),
        ),
        timeline=(
            SolidCraftTimelineExpectation(
                "BoxFeature", check_error=False, check_warning=False,
            ),
            SolidCraftTimelineExpectation(
                "ChamferFeature", check_error=False, check_warning=False,
            ),
        ),
    ),
)
