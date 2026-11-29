"""Native SolidCraft evidence for TOP Sketch after vertical-edge fillet."""

from cad_verification import (
    BodyEnvelope,
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftSketchExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="top-sketch-after-fillet",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        body_envelopes=(
            BodyEnvelope((-50.0, -35.0, 0.0), (50.0, 35.0, 10.0)),
        ),
        bounds_tolerance=0.01,
        named_bodies=(
            SolidCraftBodyExpectation(
                closed=True,
                volume_mm3=68319.64594300513,
                volume_tolerance=0.5,
                face_type_counts={"cylinder": 1},
            ),
        ),
        sketch_count=1,
        sketches=(
            SolidCraftSketchExpectation(name="Top hole", status="solved"),
        ),
    ),
)
