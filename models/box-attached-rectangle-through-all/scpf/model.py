"""TOP-attached rectangular THROUGH_ALL cut on a Box target."""


class BoxAttachedRectangleThroughAll:
    width = 80.0
    depth = 50.0
    height = 12.0
    cut_width = 20.0
    cut_depth = 10.0

    def build(self):
        plate = Box(
            self.width,
            self.depth,
            self.height,
            anchor=Anchor.BOTTOM,
        )

        with Sketch(name="Window", on=plate, parent=Anchor.TOP) as window:
            rectangle = Rectangle2D(self.cut_width, self.cut_depth)
            window.add(rectangle, offset=(12.0, -6.0))

        return plate - window.extrude(Depth.THROUGH_ALL)


BoxAttachedRectangleThroughAll()
