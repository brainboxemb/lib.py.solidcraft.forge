"""TOP-attached rectangular finite cut on a primitive Box target."""


class BoxAttachedRectanglePocket:
    width = 80.0
    depth = 50.0
    height = 12.0
    pocket_width = 20.0
    pocket_length = 10.0
    pocket_depth = 5.0

    def build(self):
        plate = Box(
            self.width,
            self.depth,
            self.height,
            anchor=Anchor.BOTTOM,
        )

        with Sketch(name="Pocket", on=plate, parent=Anchor.TOP) as pocket:
            rectangle = Rectangle2D(self.pocket_width, self.pocket_length)
            pocket.add(rectangle, offset=(12.0, -6.0))

        return plate - pocket.extrude(-self.pocket_depth)


BoxAttachedRectanglePocket()
