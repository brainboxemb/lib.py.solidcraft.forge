"""Standalone rectangular Sketch extrusion shared by SolidCraft and Mitcad."""


class RectangleExtrude:
    width = 48.0
    depth = 28.0
    height = 8.0
    center_x = 12.0
    center_y = -6.0

    def build(self):
        with Sketch(name="Rectangle profile", plane="XY") as profile:
            rectangle = Rectangle2D(self.width, self.depth)
            profile.add(rectangle, offset=(self.center_x, self.center_y))
        return profile.extrude(self.height)


RectangleExtrude()
