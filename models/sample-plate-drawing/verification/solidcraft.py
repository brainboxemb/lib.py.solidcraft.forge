"""Native geometry qualification for the Sample Plate Drawing owner.

Drawing structure is qualified during the SCPF build from replay-bound native
drawing.inspect evidence published beside the PDF/PNG artifacts.
"""
import math

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftTimelineExpectation,
    SolidCraftVerification,
)


ROUNDED_PLATE_VOLUME = (
    80 * 50 - 4 * (6**2 - math.pi * 6**2 / 4)
) * 8
BOSS_VOLUME = math.pi * 12**2 * 14
PATTERN_HOLE_VOLUME = 2 * math.pi * 4**2 * 8
CENTRAL_BORE_VOLUME = math.pi * 6**2 * 22
EXPECTED_VOLUME = (
    ROUNDED_PLATE_VOLUME
    + BOSS_VOLUME
    - PATTERN_HOLE_VOLUME
    - CENTRAL_BORE_VOLUME
)


VERIFICATION = SolidCraftVerification(
    verification_id="sample-plate-drawing",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(
            BodyEnvelope((-40, -25, 0), (40, 25, 22)),
        ),
        bounds_tolerance=0.01,
        named_bodies=(
            SolidCraftBodyExpectation(
                closed=True,
                volume_mm3=EXPECTED_VOLUME,
                volume_tolerance=0.01,
            ),
        ),
        timeline=(
            SolidCraftTimelineExpectation("Sketch", check_error=False),
            SolidCraftTimelineExpectation("ExtrudeFeature", check_error=False),
            SolidCraftTimelineExpectation("FilletFeature", check_error=False),
            SolidCraftTimelineExpectation("Sketch", check_error=False),
            SolidCraftTimelineExpectation("ExtrudeFeature", check_error=False),
            SolidCraftTimelineExpectation(
                "RectangularPatternFeature",
                check_error=False,
            ),
            SolidCraftTimelineExpectation("CylinderFeature", check_error=False),
            SolidCraftTimelineExpectation("HoleFeature", check_error=False),
        ),
    ),
)
