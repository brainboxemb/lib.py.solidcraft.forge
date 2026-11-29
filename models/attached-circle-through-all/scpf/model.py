"""TOP-attached circular Sketch THROUGH_ALL cut shared by SolidCraft and Mitcad."""


class AttachedCircleThroughAll:
    disc_diameter = 60.0
    thickness = 12.0
    bore_diameter = 10.0

    def build(self):
        with Sketch(name="Disc", plane="XY") as disc:
            Circle2D(d=self.disc_diameter)
        body = disc.extrude(self.thickness)

        with Sketch(name="Bore", on=body, parent=Anchor.TOP) as bore:
            Circle2D(d=self.bore_diameter)

        return body - bore.extrude(Depth.THROUGH_ALL)


AttachedCircleThroughAll()
