"""Native saved-design verification for #1004."""

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftTimelineExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="native-snap-fit",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(BodyEnvelope((-20, -20, 0), (20, 20, 19)),),
        bounds_tolerance=0.01,
        parameters={
            "snap_length": 15,
            "snap_thickness": 1.5,
            "snap_width": 6,
            "catch_depth": 1,
            "catch_length": 3,
        },
        parameter_match="subset",
        named_bodies=(SolidCraftBodyExpectation(
            closed=True,
            volume_mm3=6544,
            volume_tolerance=0.01,
        ),),
        timeline=(
            SolidCraftTimelineExpectation("BoxFeature"),
            SolidCraftTimelineExpectation("SnapFitFeature"),
        ),
    ),
)
