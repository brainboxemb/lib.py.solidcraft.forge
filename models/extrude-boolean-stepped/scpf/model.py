"""Three standalone Sketch extrusions form a bored stepped cylinder."""


class ExtrudeBooleanStepped:
    base_diameter = 40.0
    base_height = 10.0
    boss_diameter = 20.0
    boss_offset = 8.0
    boss_height = 12.0
    bore_diameter = 8.0

    def build(self):
        with Sketch(name="Base profile", plane="XY") as base:
            Circle2D(d=self.base_diameter)
        with Sketch(name="Boss profile", plane="XY", offset=self.boss_offset) as boss:
            Circle2D(d=self.boss_diameter)
        with Sketch(name="Bore profile", plane="XY") as bore:
            Circle2D(d=self.bore_diameter)

        return (
            base.extrude(self.base_height)
            + boss.extrude(self.boss_height)
            - bore.extrude(self.boss_offset + self.boss_height + 2.0)
        )


ExtrudeBooleanStepped()
