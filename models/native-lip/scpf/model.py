"""Native typed Lip qualification."""


class NativeLip:
    lip_width = 2.0
    lip_height = 3.0

    def build(self):
        enclosure = Box(
            50,
            40,
            20,
            anchor=Anchor.BOTTOM,
        ).shell(3, open=Faces.TOP)
        lip = Lip(
            width=self.lip_width,
            height=self.lip_height,
        ).at(0, -18.5, 20)
        return enclosure + lip


NativeLip()
