"""Declarative native verification for hollow-primitives."""

from cad_verification import (
    BodyEnvelope,
    SolidCraftModelExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="hollow-primitives",
    baseline=SolidCraftModelExpectation(
        body_count=3,
        body_envelopes=(
            BodyEnvelope((-50.0, -15.0, 0.0), (-20.0, 15.0, 50.0)),
            BodyEnvelope((15.0, -10.0, 0.0), (55.0, 10.0, 50.0)),
            BodyEnvelope((65.0, -15.0, 0.0), (115.0, 15.0, 50.0)),
        ),
        bounds_tolerance=0.01,
    ),
)
