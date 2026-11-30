"""Native typed SnapFit qualification."""


class NativeSnapFit:
    snap_length = 15.0
    snap_thickness = 1.5
    snap_width = 6.0
    catch_depth = 1.0
    catch_length = 3.0

    def build(self):
        plate = Box(
            40,
            40,
            4,
            anchor=Anchor.BOTTOM,
        )
        snap_fit = SnapFit(
            length=self.snap_length,
            thickness=self.snap_thickness,
            width=self.snap_width,
            catch_depth=self.catch_depth,
            catch_length=self.catch_length,
            hook=(1, 0, 0),
        ).at(0, 0, 4)
        return plate + snap_fit


NativeSnapFit()
