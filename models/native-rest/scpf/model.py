"""Native typed Rest qualification."""


class NativeRest:
    rest_width = 10.0
    rest_length = 20.0
    rest_height = 4.0

    def build(self):
        plate = Box(
            60,
            60,
            3,
            anchor=Anchor.BOTTOM,
        )
        rest = Rest(
            width=self.rest_width,
            length=self.rest_length,
            height=self.rest_height,
            along=(1, 0, 0),
        ).at(0, 0, 3)
        return plate + rest


NativeRest()
