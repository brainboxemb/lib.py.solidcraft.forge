"""Contract fixture: named suppressible Boolean feature plus configuration."""

from scpf import Box, Cylinder, Parameter, feature

MODEL_NAME = "ConfiguredBoolean"

bore = Parameter("bore", 8.0)
body = Box(40, 30, 10)

with feature("installed", suppressed=True) as installed:
    body = body - Cylinder(d=bore, h=20)

MODEL = body.configure(
    active="Free",
    columns=(installed,),
    rows={
        "Free": (True,),
        "Installed": (False,),
    },
)
