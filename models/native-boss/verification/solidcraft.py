"""Native saved-design verification for #957."""

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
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
        named_bodies=(SolidCraftBodyExpectation(closed=True),),
    ),
)
