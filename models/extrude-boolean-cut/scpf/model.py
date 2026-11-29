"""Boolean qualification: a standalone Sketch Extrude cuts a primitive body."""


class ExtrudeBooleanCut:
    width = 60.0
    depth = 40.0
    height = 12.0
    bore_diameter = 10.0
    cutter_height = 20.0

    def build(self):
        body = Box(
            self.width,
            self.depth,
            self.height,
            anchor=Anchor.BOTTOM,
        )

        with Sketch(name="Bore profile", plane="XY") as bore:
            Circle2D(d=self.bore_diameter)

        cutter = bore.extrude(self.cutter_height)
        return body - cutter


ExtrudeBooleanCut()
