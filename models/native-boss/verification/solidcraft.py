"""Native saved-design verification for #957."""
import math

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftTimelineExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="native-boss",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(BodyEnvelope((-25, -20, 0), (25, 20, 16)),),
        bounds_tolerance=0.01,
        parameters={
            "boss_diameter": 10,
            "boss_height": 8,
            "boss_hole_diameter": 3,
        },
        parameter_match="subset",
        named_bodies=(SolidCraftBodyExpectation(
            closed=True,
            volume_mm3=16000 + math.pi * (5**2 - 1.5**2) * 8,
            volume_tolerance=0.01,
            face_count=10,
            face_type_counts={"cylinder": 2, "plane": 8},
        ),),
        timeline=(
            SolidCraftTimelineExpectation("BoxFeature"),
            SolidCraftTimelineExpectation("BossFeature"),
        ),
    ),
)
