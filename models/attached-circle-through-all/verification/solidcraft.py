"""Native SolidCraft evidence for the TOP-attached through-all bore."""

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
    verification_id="attached-circle-through-all",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(
            BodyEnvelope((-30.0, -30.0, 0.0), (30.0, 30.0, 12.0)),
        ),
        bounds_tolerance=0.01,
        named_bodies=(
            SolidCraftBodyExpectation(
                closed=True,
                volume_mm3=math.pi * (30.0**2 - 5.0**2) * 12.0,
                volume_tolerance=0.5,
                face_type_counts={"cylinder": 2},
            ),
        ),
        sketch_count=2,
        sketches=(
            SolidCraftSketchExpectation(name="Disc", status="solved"),
            SolidCraftSketchExpectation(name="Bore", status="solved"),
        ),
        timeline=(
            SolidCraftTimelineExpectation(
                "Sketch", name="Disc", check_name=True,
                check_error=False, check_warning=False,
            ),
            SolidCraftTimelineExpectation(
                "ExtrudeFeature", name="Extrude1", check_name=True,
                check_error=False, check_warning=False,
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
