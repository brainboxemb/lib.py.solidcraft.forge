"""Contract fixture: one parameterized typed primitive supported by both backends."""

from scpf import Anchor, Box, Parameter

MODEL_NAME = "SimpleBox"

length = Parameter("length", 40.0)
width = Parameter("width", 30.0)
height = Parameter("height", 10.0)

MODEL = Box(
    length,
    width,
    height,
    anchor=Anchor.BOTTOM,
)
