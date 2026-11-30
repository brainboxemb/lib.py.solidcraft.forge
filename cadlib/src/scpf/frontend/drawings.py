"""Own drawing authoring value objects in the frontend layer.

Inputs: drawing views, notes, dimensions, revisions and semantic model targets.
Outputs: immutable drawing presentation values consumed by final-design normalization.
Lifecycle: Active frontend owner.
"""

from dataclasses import dataclass
from math import isfinite

from .scalars import _pv as pv

@dataclass(frozen=True)
class DrawingView:
    """Placement/display override for one standard drawing view."""

    at: tuple[float, float] | None = None
    scale: str | None = None
    visual_style: str | None = None

    def __post_init__(self):
        if self.at is not None:
            object.__setattr__(self, "at", _drawing_xy(self.at, "drawing view at"))
        if self.scale is not None:
            if not isinstance(self.scale, str) or not self.scale.strip():
                raise ValueError("drawing view scale must be non-empty text")
            object.__setattr__(self, "scale", self.scale.strip())
        if self.visual_style is not None:
            if self.visual_style != "shaded":
                raise ValueError(
                    "drawing view visual_style currently supports only 'shaded'"
                )


@dataclass(frozen=True)
class DrawingNote:
    """One native sheet note positioned in paper millimetres."""

    content: str
    at: tuple[float, float]
    cap_mm: float = 3.5
    align: str = "left"

    def __post_init__(self):
        if not isinstance(self.content, str) or not self.content.strip():
            raise ValueError("drawing note content must be non-empty text")
        object.__setattr__(self, "content", self.content.strip())
        object.__setattr__(self, "at", _drawing_xy(self.at, "drawing note at"))
        cap = float(self.cap_mm)
        if not isfinite(cap) or not 0.5 <= cap <= 100:
            raise ValueError("drawing note cap_mm must be between 0.5 and 100")
        object.__setattr__(self, "cap_mm", cap)
        if self.align not in {"left", "centre", "right"}:
            raise ValueError(
                "drawing note align must be left, centre or right"
            )


@dataclass(frozen=True)
class DrawingRevision:
    """One native drawing revision row."""

    revision: str | None = None
    description: str | None = None
    designer: str | None = None
    checker: str | None = None
    date: str | None = None
    hidden: bool = False

    def __post_init__(self):
        values = {}
        for name in ("revision", "description", "designer", "checker", "date"):
            value = getattr(self, name)
            if value is not None:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        f"drawing revision {name} must be non-empty text"
                    )
                value = value.strip()
                object.__setattr__(self, name, value)
                values[name] = value
        if not values:
            raise ValueError("drawing revision requires at least one text field")
        if not isinstance(self.hidden, bool):
            raise ValueError("drawing revision hidden must be a bool")


@dataclass(frozen=True)
class DrawingDimension:
    """One native drawing dimension resolved from model-space picks."""

    view: str
    kind: str
    a: tuple[float, float, float] | None = None
    b: tuple[float, float, float] | None = None
    edge: tuple[float, float, float] | None = None
    direction: str = "aligned"
    diameter: bool | None = None
    offset_mm: float = 10.0
    override_text: str | None = None
    decimals: int = 2
    line_through_mm: tuple[float, float] | None = None

    @classmethod
    def linear(
        cls,
        view,
        a,
        b,
        *,
        direction="aligned",
        offset_mm=10,
        override_text=None,
        decimals=2,
        line_through_mm=None,
    ):
        """Dimension two model corners/points in one drawing view."""

        return cls(
            view=view,
            kind="linear",
            a=a,
            b=b,
            direction=direction,
            offset_mm=offset_mm,
            override_text=override_text,
            decimals=decimals,
            line_through_mm=line_through_mm,
        )

    @classmethod
    def faces(
        cls,
        view,
        a,
        b,
        *,
        direction="aligned",
        offset_mm=10,
        override_text=None,
        decimals=2,
        line_through_mm=None,
    ):
        """Dimension two parallel planar model faces in one drawing view."""

        return cls(
            view=view,
            kind="faces",
            a=a,
            b=b,
            direction=direction,
            offset_mm=offset_mm,
            override_text=override_text,
            decimals=decimals,
            line_through_mm=line_through_mm,
        )

    @classmethod
    def radial(
        cls,
        view,
        edge,
        *,
        diameter=None,
        offset_mm=10,
        override_text=None,
        decimals=2,
        line_through_mm=None,
    ):
        """Dimension one circular edge seen face-on in one drawing view."""

        return cls(
            view=view,
            kind="radial",
            edge=edge,
            diameter=diameter,
            offset_mm=offset_mm,
            override_text=override_text,
            decimals=decimals,
            line_through_mm=line_through_mm,
        )

    def __post_init__(self):
        if self.view not in {"front", "top", "right", "iso"}:
            raise ValueError(
                "drawing dimension view must be front, top, right or iso"
            )
        if self.kind not in {"linear", "faces", "radial"}:
            raise ValueError(
                "drawing dimension kind must be linear, faces or radial"
            )
        if self.kind in {"linear", "faces"}:
            if self.a is None or self.b is None or self.edge is not None:
                raise ValueError(
                    f"{self.kind} drawing dimension requires a and b"
                )
            object.__setattr__(self, "a", _drawing_xyz(self.a, "dimension a"))
            object.__setattr__(self, "b", _drawing_xyz(self.b, "dimension b"))
            if self.direction not in {"aligned", "horizontal", "vertical"}:
                raise ValueError(
                    "linear drawing dimension direction must be aligned, "
                    "horizontal or vertical"
                )
            if self.diameter is not None:
                raise ValueError(
                    f"{self.kind} drawing dimension has no diameter flag"
                )
        else:
            if self.edge is None or self.a is not None or self.b is not None:
                raise ValueError("radial drawing dimension requires edge")
            object.__setattr__(
                self,
                "edge",
                _drawing_xyz(self.edge, "dimension edge"),
            )
            if self.diameter is not None and not isinstance(self.diameter, bool):
                raise ValueError("radial dimension diameter must be bool or None")

        offset = float(self.offset_mm)
        if not isfinite(offset):
            raise ValueError("drawing dimension offset_mm must be finite")
        object.__setattr__(self, "offset_mm", offset)
        if (
            isinstance(self.decimals, bool)
            or not isinstance(self.decimals, int)
            or not 0 <= self.decimals <= 6
        ):
            raise ValueError("drawing dimension decimals must be 0..6")
        if self.override_text is not None:
            if (
                not isinstance(self.override_text, str)
                or not self.override_text.strip()
            ):
                raise ValueError(
                    "drawing dimension override_text must be non-empty text"
                )
            object.__setattr__(
                self,
                "override_text",
                self.override_text.strip(),
            )
        if self.line_through_mm is not None:
            object.__setattr__(
                self,
                "line_through_mm",
                _drawing_xy(
                    self.line_through_mm,
                    "drawing dimension line_through_mm",
                ),
            )


@dataclass(frozen=True)
class ComponentDrawing:
    """One native SolidCraft drawing owned by the final design."""

    name: str
    target_occurrence_id: int
    template: str = "iso-a4-part"
    sheet_name: str = "Sheet 1"
    pdf_path: str = ""
    scale: str | None = None
    gap_mm: float = 20.0
    views: tuple[tuple[str, DrawingView], ...] = ()
    properties: tuple[tuple[str, str], ...] = ()
    title_block: tuple[tuple[str, str | None], ...] = ()
    title_block_style: str | None = None
    revision: DrawingRevision | None = None
    notes: tuple[DrawingNote, ...] = ()
    dimensions: tuple[DrawingDimension, ...] = ()



def _drawing_xy(value, name):
    """Return one finite drawing-paper XY pair."""

    if isinstance(value, (str, bytes)):
        raise ValueError(f"{name} must be an (x, y) pair")
    try:
        values = tuple(value)
    except TypeError as exc:
        raise ValueError(f"{name} must be an (x, y) pair") from exc
    if len(values) != 2:
        raise ValueError(f"{name} must be an (x, y) pair")
    result = tuple(float(pv(item)) for item in values)
    if not all(isfinite(item) for item in result):
        raise ValueError(f"{name} must contain finite values")
    return result


def _drawing_xyz(value, name):
    """Return one finite model-space XYZ pick."""

    if isinstance(value, (str, bytes)):
        raise ValueError(f"{name} must be an (x, y, z) point")
    try:
        values = tuple(value)
    except TypeError as exc:
        raise ValueError(f"{name} must be an (x, y, z) point") from exc
    if len(values) != 3:
        raise ValueError(f"{name} must be an (x, y, z) point")
    result = tuple(float(pv(item)) for item in values)
    if not all(isfinite(item) for item in result):
        raise ValueError(f"{name} must contain finite values")
    return result


__all__ = [
    "DrawingView",
    "DrawingNote",
    "DrawingRevision",
    "DrawingDimension",
    "ComponentDrawing",
]
