"""Contract fixture: parameterized Sketch/profile -> negative ExtrudeIR."""

from scpf import Circle2D, Parameter, Sketch

MODEL_NAME = "NegativeCircleExtrude"

diameter = Parameter("diameter", 20.0)
height = Parameter("height", 30.0)

with Sketch(plane="XY") as sketch:
    Circle2D(d=diameter)

MODEL = sketch.extrude(-height)
