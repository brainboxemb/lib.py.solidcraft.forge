"""Standalone rectangular Sketch extrusion shared by SolidCraft and Mitcad."""


class RectangleExtrude:
    width = 48.0
    depth = 28.0
    height = 8.0

    def build(self):
        with Sketch(name="Rectangle profile", plane="XY") as profile:
            rectangle = Rectangle2D(self.width, self.depth)
            profile.add(rectangle, offset=(12.0, -6.0))
        return profile.extrude(self.height)


RectangleExtrude()
