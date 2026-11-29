"""Native SolidCraft evidence for the stepped ExtrudeIR Boolean owner."""

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="extrude-boolean-stepped",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(
            BodyEnvelope((-20.0, -20.0, 0.0), (20.0, 20.0, 20.0)),
        ),
        bounds_tolerance=0.01,
        named_bodies=(SolidCraftBodyExpectation(closed=True),),
    ),
)
