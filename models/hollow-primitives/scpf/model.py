"""Qualification model for round and rectangular hollow primitives."""

from scpf import (
    Anchor,
    OvalTube,
    Placement,
    RectTube,
    Tube,
    assembly,
    component,
)


@component
class RoundSection:
    def build(self):
        return Tube(
            d=30,
            wall=3,
            h=50,
            anchor=Anchor.BOTTOM,
        )


@component
class RectangularSection:
    def build(self):
        return RectTube(
            40,
            20,
            2,
            50,
            anchor=Anchor.BOTTOM,
        )


@component
class OvalSection:
    def build(self):
        return OvalTube(
            50,
            30,
            3,
            50,
            anchor=Anchor.BOTTOM,
        )


@assembly
class HollowPrimitives:
    def build(self):
        round_section = RoundSection(
            name="round",
            placement=Placement(x=-35),
        )
        rectangular_section = RectangularSection(
            name="rectangular",
            placement=Placement(x=35),
        )
        oval_section = OvalSection(
            name="oval",
            placement=Placement(x=90),
        )
        return round_section + rectangular_section + oval_section


HollowPrimitives()
