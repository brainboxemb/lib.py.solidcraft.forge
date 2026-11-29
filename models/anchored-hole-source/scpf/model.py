"""Pre-pattern qualification stage from anchored-holes.

A parameter-driven Rectangle Sketch is extruded into the plate, then one
parameter-driven TOP-attached Circle is cut THROUGH_ALL. The later rectangular
feature pattern deliberately remains outside this owner.
"""


class AnchoredHoleSource:
    width = 100.0
    depth = 60.0
    thickness = 10.0
    spacing = 40.0
    hole_diameter = 8.0

    def build(self):
        with Sketch(name="Base", plane="XY") as sketch:
            profile = Rectangle2D(self.width, self.depth)
            sketch.add(
                profile,
                offset=(self.width / 2, self.depth / 2),
            )
        plate = sketch.extrude(self.thickness)

        with Sketch(name="Hole", on=plate, parent=Anchor.TOP) as hole:
            hole.add(
                Circle2D(d=self.hole_diameter),
                offset=(
                    self.width / 2,
                    (self.depth - self.spacing) / 2,
                ),
            )

        return plate - hole.extrude(Depth.THROUGH_ALL)


AnchoredHoleSource()
