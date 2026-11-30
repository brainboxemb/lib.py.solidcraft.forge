"""Native saved-design verification for #1000."""

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftTimelineExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="native-rest",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(BodyEnvelope((-30, -30, 0), (30, 30, 7)),),
        bounds_tolerance=0.01,
        parameters={
            "rest_width": 10,
            "rest_length": 20,
            "rest_height": 4,
        },
        parameter_match="subset",
        named_bodies=(SolidCraftBodyExpectation(
            closed=True,
            volume_mm3=11600,
            volume_tolerance=0.01,
        ),),
        timeline=(
            SolidCraftTimelineExpectation("BoxFeature"),
            SolidCraftTimelineExpectation("RestFeature"),
        ),
    ),
)
