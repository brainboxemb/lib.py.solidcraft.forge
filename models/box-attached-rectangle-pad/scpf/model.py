"""TOP-attached rectangular finite join on a primitive Box target."""


class BoxAttachedRectanglePad:
    width = 80.0
    depth = 50.0
    height = 12.0
    pad_width = 20.0
    pad_depth = 10.0
    pad_height = 8.0

    def build(self):
        plate = Box(
            self.width,
            self.depth,
            self.height,
            anchor=Anchor.BOTTOM,
        )

        with Sketch(name="Pad", on=plate, parent=Anchor.TOP) as pad:
            rectangle = Rectangle2D(self.pad_width, self.pad_depth)
            pad.add(rectangle, offset=(12.0, -6.0))

        return plate + pad.extrude(self.pad_height)


BoxAttachedRectanglePad()
