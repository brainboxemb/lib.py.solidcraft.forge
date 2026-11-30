"""Native saved-design verification for #963."""

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftTimelineExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="native-lip",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(BodyEnvelope((-25, -20, 0), (25, 20, 23)),),
        bounds_tolerance=0.01,
        parameters={
            "lip_width": 2,
            "lip_height": 3,
        },
        parameter_match="subset",
        named_bodies=(SolidCraftBodyExpectation(
            closed=True,
            volume_mm3=15552,
            volume_tolerance=0.01,
        ),),
        timeline=(
            SolidCraftTimelineExpectation("BoxFeature"),
            SolidCraftTimelineExpectation("ShellFeature"),
            SolidCraftTimelineExpectation("LipFeature"),
        ),
    ),
)
