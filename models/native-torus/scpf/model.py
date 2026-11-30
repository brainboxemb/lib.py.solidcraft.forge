"""Native typed Torus qualification."""


class NativeTorus:
    major_radius = 20.0
    minor_radius = 5.0

    def build(self):
        return Torus(
            major=self.major_radius,
            minor=self.minor_radius,
        )


NativeTorus()
