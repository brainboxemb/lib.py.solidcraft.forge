"""Native SolidCraft evidence for a Box TOP-attached through bore."""

import math

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftSketchExpectation,
    SolidCraftTimelineExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="box-attached-circle-through-all",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(
            BodyEnvelope((-40.0, -25.0, 0.0), (40.0, 25.0, 12.0)),
        ),
        bounds_tolerance=0.01,
        named_bodies=(
            SolidCraftBodyExpectation(
                closed=True,
                volume_mm3=80.0 * 50.0 * 12.0 - math.pi * 4.0**2 * 12.0,
                volume_tolerance=0.5,
                face_type_counts={"cylinder": 1},
            ),
        ),
        sketch_count=1,
        sketches=(
            SolidCraftSketchExpectation(name="Bore", status="solved"),
        ),
        timeline=(
            SolidCraftTimelineExpectation(
                "BoxFeature", check_error=False, check_warning=False,
            ),
            SolidCraftTimelineExpectation(
                "Sketch", name="Bore", check_name=True,
                check_error=False, check_warning=False,
            ),
            SolidCraftTimelineExpectation(
                "ExtrudeFeature", name="Bore", check_name=True,
                check_error=False, check_warning=False,
            ),
        ),
    ),
)
