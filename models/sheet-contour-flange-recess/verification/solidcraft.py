"""Native verification for the #845 contour-flange recess replay fixture."""

from cad_verification import (
    SolidCraftBodyExpectation,
    SolidCraftModelExpectation,
    SolidCraftSketchExpectation,
    SolidCraftVerification,
)


VERIFICATION = SolidCraftVerification(
    verification_id="sheet-contour-flange-recess",
    baseline=SolidCraftModelExpectation(
        body_count=1,
        parameters={
            "length": 250.0,
        },
        parameter_match="subset",
        named_bodies=(
            SolidCraftBodyExpectation(
                sheet_metal=True,
                closed=True,
                # Retain the accepted physical volume and bore position.
                volume_mm3=19153.155812273144,
                volume_tolerance=0.02,
                center_of_mass=(0.0, 125.70078957355939, -10.834647524029249),
                center_of_mass_tolerance=0.001,
            ),
        ),
        sketch_count=2,
        sketches=(
            SolidCraftSketchExpectation(
                name="C profile",
                profiles=0,
                curves=5,
            ),
            SolidCraftSketchExpectation(
                name="Broad face recess",
                profiles=1,
                curves=1,
            ),
        ),
    ),
)
