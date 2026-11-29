"""TOP-attached circular THROUGH_ALL cut on a Box target."""


class BoxAttachedCircleThroughAll:
    width = 80.0
    depth = 50.0
    height = 12.0
    bore_diameter = 8.0
    bore_x = 15.0

    def build(self):
        plate = Box(
            self.width,
            self.depth,
            self.height,
            anchor=Anchor.BOTTOM,
        )

        with Sketch(name="Bore", on=plate, parent=Anchor.TOP) as bore:
            bore.add(
                Circle2D(d=self.bore_diameter),
                offset=(self.bore_x, 0),
            )

        return plate - bore.extrude(Depth.THROUGH_ALL)


BoxAttachedCircleThroughAll()
