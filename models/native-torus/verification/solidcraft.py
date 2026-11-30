"""Native saved-design verification for #953."""
import math

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftTimelineExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="native-torus",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(BodyEnvelope((-25, -25, -5), (25, 25, 5)),),
        bounds_tolerance=0.01,
        parameters={"major_radius": 20, "minor_radius": 5},
        parameter_match="subset",
        named_bodies=(SolidCraftBodyExpectation(
            closed=True,
            volume_mm3=1000 * math.pi**2,
            volume_tolerance=0.5,
            face_type_counts={"torus": 1},
        ),),
        timeline=(
            SolidCraftTimelineExpectation(
                "TorusFeature",
                check_name=False,
                check_error=False,
                check_warning=False,
            ),
        ),
    ),
)
