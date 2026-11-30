"""Native SolidCraft verification for Cone Boolean feature compilation."""

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftTimelineExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="cone-boolean",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(
            BodyEnvelope(
                (-25.0, -20.0, 0.0),
                (25.0, 20.0, 26.0),
            ),
        ),
        bounds_tolerance=0.01,
        named_bodies=(
            SolidCraftBodyExpectation(
                closed=True,
                volume_mm3=40741.85831691334,
                volume_tolerance=0.01,
                face_type_counts={"cone": 1},
            ),
        ),
        timeline=(
            SolidCraftTimelineExpectation("BoxFeature"),
            SolidCraftTimelineExpectation("FilletFeature"),
            SolidCraftTimelineExpectation("ConeFeature"),
        ),
    ),
)
