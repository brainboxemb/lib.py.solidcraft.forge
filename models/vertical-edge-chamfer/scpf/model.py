"""Equal-distance chamfer on the four vertical edges of a Box."""


class VerticalEdgeChamfer:
    width = 60.0
    depth = 40.0
    height = 12.0
    chamfer_distance = 2.0

    def build(self):
        body = Box(
            self.width,
            self.depth,
            self.height,
            anchor=Anchor.BOTTOM,
        )
        return body.chamfer(
            self.chamfer_distance,
            edges=Edges.VERTICAL,
        )


VerticalEdgeChamfer()
