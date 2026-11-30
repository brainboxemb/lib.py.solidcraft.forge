"""Initial native saved-design verification for #963."""

from cad_verification import (
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="native-lip",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        parameters={
            "lip_width": 2,
            "lip_height": 3,
        },
        parameter_match="subset",
        named_bodies=(SolidCraftBodyExpectation(closed=True),),
    ),
)
