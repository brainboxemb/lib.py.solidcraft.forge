"""TOP-attached Sketch after a native vertical-edge fillet.

The fillet intentionally precedes the attached Sketch so the support face must
be resolved from the resulting topology rather than carried across history.
"""


class TopSketchAfterFillet:
    def build(self):
        plate = Box(100, 70, 10, anchor=Anchor.BOTTOM)
        plate = plate.fillet(8, edges=Edges.VERTICAL)

        with Sketch(
            name="Top hole",
            on=plate,
            parent=Anchor.TOP,
        ) as hole:
            Circle2D(d=12)

        return plate - hole.extrude(Depth.THROUGH_ALL)


TopSketchAfterFillet()
