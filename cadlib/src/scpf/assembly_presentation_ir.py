"""Backend-neutral Assembly presentation semantic IR."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite


def _finite_pair(value, label):
    if (
        not isinstance(value, tuple)
        or len(value) != 2
        or any(
            isinstance(item, bool)
            or not isinstance(item, (int, float))
            or not isfinite(item)
            for item in value
        )
    ):
        raise ValueError(f"{label} must contain two finite numbers")


def _finite_point(value, label):
    if (
        not isinstance(value, tuple)
        or len(value) != 3
        or any(
            isinstance(item, bool)
            or not isinstance(item, (int, float))
            or not isfinite(item)
            for item in value
        )
    ):
        raise ValueError(f"{label} must contain three finite numbers")


@dataclass(frozen=True)
class ExplodedViewIR:
    """One named exploded presentation over semantic occurrences."""

    name: str
    scale: float | None = None
    moves: tuple[tuple[str, tuple[float, float, float]], ...] = ()

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("ExplodedViewIR name must be non-empty text")
        if self.scale is not None and (
            isinstance(self.scale, bool)
            or not isinstance(self.scale, (int, float))
            or not isfinite(self.scale)
            or self.scale <= 0
        ):
            raise ValueError("ExplodedViewIR scale must be positive finite")
        if self.scale is not None and self.moves:
            raise ValueError("ExplodedViewIR uses scale or explicit moves")
        seen = set()
        for occurrence, translation in self.moves:
            if not isinstance(occurrence, str) or not occurrence.startswith("occurrence_"):
                raise ValueError("ExplodedViewIR move requires semantic occurrence id")
            if occurrence in seen:
                raise ValueError("ExplodedViewIR occurrence move must be unique")
            _finite_point(translation, "ExplodedViewIR translation")
            if not any(translation):
                raise ValueError("ExplodedViewIR translation must be non-zero")
            seen.add(occurrence)


@dataclass(frozen=True)
class DrawingViewIR:
    at: tuple[float, float] | None = None
    scale: str | None = None
    visual_style: str | None = None

    def __post_init__(self):
        if self.at is not None:
            _finite_pair(self.at, "DrawingViewIR at")
        if self.scale is not None and (
            not isinstance(self.scale, str) or not self.scale
        ):
            raise ValueError("DrawingViewIR scale must be non-empty text")
        if self.visual_style not in {None, "shaded"}:
            raise ValueError("DrawingViewIR visual_style is unsupported")


@dataclass(frozen=True)
class DrawingNoteIR:
    content: str
    at: tuple[float, float]
    cap_mm: float = 3.5
    align: str = "left"

    def __post_init__(self):
        if not isinstance(self.content, str) or not self.content:
            raise ValueError("DrawingNoteIR content must be non-empty text")
        _finite_pair(self.at, "DrawingNoteIR at")
        if (
            isinstance(self.cap_mm, bool)
            or not isinstance(self.cap_mm, (int, float))
            or not isfinite(self.cap_mm)
            or not 0.5 <= self.cap_mm <= 100
        ):
            raise ValueError("DrawingNoteIR cap_mm must be between 0.5 and 100")
        if self.align not in {"left", "centre", "right"}:
            raise ValueError("DrawingNoteIR align is unsupported")


@dataclass(frozen=True)
class DrawingRevisionIR:
    revision: str | None = None
    description: str | None = None
    designer: str | None = None
    checker: str | None = None
    date: str | None = None
    hidden: bool = False

    def __post_init__(self):
        values = (
            self.revision,
            self.description,
            self.designer,
            self.checker,
            self.date,
        )
        if not any(value is not None for value in values):
            raise ValueError("DrawingRevisionIR requires one text field")
        if any(
            value is not None and (not isinstance(value, str) or not value)
            for value in values
        ):
            raise ValueError("DrawingRevisionIR text fields must be non-empty")
        if not isinstance(self.hidden, bool):
            raise ValueError("DrawingRevisionIR hidden must be bool")


@dataclass(frozen=True)
class DrawingDimensionIR:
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

    def __post_init__(self):
        if self.view not in {"front", "top", "right", "iso"}:
            raise ValueError("DrawingDimensionIR view is unsupported")
        if self.kind not in {"linear", "faces", "radial"}:
            raise ValueError("DrawingDimensionIR kind is unsupported")
        if self.kind in {"linear", "faces"}:
            if self.a is None or self.b is None or self.edge is not None:
                raise ValueError("linear/faces DrawingDimensionIR requires a and b")
            _finite_point(self.a, "DrawingDimensionIR a")
            _finite_point(self.b, "DrawingDimensionIR b")
            if self.direction not in {"aligned", "horizontal", "vertical"}:
                raise ValueError("DrawingDimensionIR direction is unsupported")
            if self.diameter is not None:
                raise ValueError("linear/faces DrawingDimensionIR has no diameter")
        else:
            if self.edge is None or self.a is not None or self.b is not None:
                raise ValueError("radial DrawingDimensionIR requires edge")
            _finite_point(self.edge, "DrawingDimensionIR edge")
            if self.diameter is not None and not isinstance(self.diameter, bool):
                raise ValueError("DrawingDimensionIR diameter must be bool or None")
        if (
            isinstance(self.offset_mm, bool)
            or not isinstance(self.offset_mm, (int, float))
            or not isfinite(self.offset_mm)
        ):
            raise ValueError("DrawingDimensionIR offset_mm must be finite")
        if (
            isinstance(self.decimals, bool)
            or not isinstance(self.decimals, int)
            or not 0 <= self.decimals <= 6
        ):
            raise ValueError("DrawingDimensionIR decimals must be 0..6")
        if self.override_text is not None and (
            not isinstance(self.override_text, str) or not self.override_text
        ):
            raise ValueError("DrawingDimensionIR override_text must be non-empty")
        if self.line_through_mm is not None:
            _finite_pair(self.line_through_mm, "DrawingDimensionIR line_through_mm")


@dataclass(frozen=True)
class ComponentDrawingIR:
    """One native-drawing intent targeting a semantic occurrence."""

    name: str
    target: str
    template: str = "iso-a4-part"
    sheet_name: str = "Sheet 1"
    pdf_path: str = ""
    scale: str | None = None
    gap_mm: float = 20.0
    views: tuple[tuple[str, DrawingViewIR], ...] = ()
    properties: tuple[tuple[str, str], ...] = ()
    title_block: tuple[tuple[str, str | None], ...] = ()
    title_block_style: str | None = None
    revision: DrawingRevisionIR | None = None
    notes: tuple[DrawingNoteIR, ...] = ()
    dimensions: tuple[DrawingDimensionIR, ...] = ()

    def __post_init__(self):
        for label, value in (
            ("name", self.name),
            ("target", self.target),
            ("template", self.template),
            ("sheet_name", self.sheet_name),
            ("pdf_path", self.pdf_path),
        ):
            if not isinstance(value, str) or not value:
                raise ValueError(f"ComponentDrawingIR {label} must be non-empty text")
        if not self.target.startswith("occurrence_"):
            raise ValueError("ComponentDrawingIR target must be semantic occurrence id")
        if self.scale is not None and (
            not isinstance(self.scale, str) or not self.scale
        ):
            raise ValueError("ComponentDrawingIR scale must be non-empty text")
        if (
            isinstance(self.gap_mm, bool)
            or not isinstance(self.gap_mm, (int, float))
            or not isfinite(self.gap_mm)
            or not 0 <= self.gap_mm <= 1000
        ):
            raise ValueError("ComponentDrawingIR gap_mm must be 0..1000")
        view_names = [name for name, _view in self.views]
        if len(set(view_names)) != len(view_names):
            raise ValueError("ComponentDrawingIR view overrides must be unique")
        if any(
            name not in {"front", "top", "right", "iso"}
            or not isinstance(view, DrawingViewIR)
            for name, view in self.views
        ):
            raise ValueError("ComponentDrawingIR view override is invalid")
        if self.title_block_style not in {None, "built-in", "compact"}:
            raise ValueError("ComponentDrawingIR title_block_style is unsupported")
        if self.revision is not None and not isinstance(
            self.revision, DrawingRevisionIR
        ):
            raise ValueError("ComponentDrawingIR revision must be DrawingRevisionIR")
        if any(not isinstance(note, DrawingNoteIR) for note in self.notes):
            raise ValueError("ComponentDrawingIR notes must be DrawingNoteIR")
        if any(
            not isinstance(dimension, DrawingDimensionIR)
            for dimension in self.dimensions
        ):
            raise ValueError(
                "ComponentDrawingIR dimensions must be DrawingDimensionIR"
            )


@dataclass(frozen=True)
class AssemblyPresentationIR:
    """Presentation state layered over one semantic AssemblyIR."""

    exploded_views: tuple[ExplodedViewIR, ...] = ()
    exploded_display: str | None = None
    exploded_display_set: bool = False
    drawings: tuple[ComponentDrawingIR, ...] = ()

    def __post_init__(self):
        view_names = [view.name for view in self.exploded_views]
        if len(set(view_names)) != len(view_names):
            raise ValueError("AssemblyPresentationIR exploded view names must be unique")
        if not isinstance(self.exploded_display_set, bool):
            raise ValueError("AssemblyPresentationIR exploded_display_set must be bool")
        if (
            self.exploded_display_set
            and self.exploded_display is not None
            and self.exploded_display not in view_names
        ):
            raise ValueError(
                "AssemblyPresentationIR display must reference one exploded view"
            )
        drawing_names = [drawing.name for drawing in self.drawings]
        if len(set(drawing_names)) != len(drawing_names):
            raise ValueError("AssemblyPresentationIR drawing names must be unique")
        pdf_paths = [drawing.pdf_path for drawing in self.drawings]
        if len(set(pdf_paths)) != len(pdf_paths):
            raise ValueError("AssemblyPresentationIR drawing PDF paths must be unique")
