"""Native typed Boss qualification."""


class NativeBoss:
    boss_diameter = 10.0
    boss_height = 8.0
    boss_hole_diameter = 3.0

    def build(self):
        plate = Box(50, 40, 8, anchor=Anchor.BOTTOM)
        boss = Boss(
            d=self.boss_diameter,
            h=self.boss_height,
            hole_d=self.boss_hole_diameter,
            direction=(0, 0, 1),
        ).at(0, 0, 8)
        return plate + boss


NativeBoss()
