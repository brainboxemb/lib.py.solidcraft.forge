"""Own Assembly authoring and final-design presentation state.

Inputs: reusable occurrences, attachment relationships, anchors and presentation values.
Outputs: backend-neutral Assembly authoring state for semantic design normalization.
Lifecycle: Active frontend owner.
"""

from dataclasses import dataclass, field, replace
import re
from math import isfinite

from .scalars import _pv as pv
from .selectors import Anchor, AnchorFrame, AnchorTopology
from .drawings import (
    ComponentDrawing,
    DrawingDimension,
    DrawingNote,
    DrawingRevision,
    DrawingView,
)
from .model_components import ModelInstance, _resolve_anchor_reference

@dataclass(frozen=True)
class AssemblyAnchor:
    """Named attachment reference owned by an assembly.

    The target occurrence remains the real SolidCraft attachment target; the
    reference is a standard/direct component anchor interpreted in that
    occurrence. This lets an assembly expose semantic datums without putting
    application-specific anchors on the reusable component definition.
    """

    target: ModelInstance
    reference: Anchor | str | AnchorFrame | AnchorTopology
    offset: tuple[object, object] = (0, 0)


@dataclass(frozen=True)
class ExplodedView:
    """One persistent native exploded presentation owned by an Assembly."""

    name: str
    scale: float | None = None
    moves: tuple[tuple[int, tuple[float, float, float]], ...] = ()


@dataclass(frozen=True)
class Assembly:
    """Ordered collection of reusable model occurrences."""

    instances: tuple[ModelInstance, ...]
    anchors: tuple[tuple[str, AssemblyAnchor], ...] = ()
    exploded_views: tuple[ExplodedView, ...] = ()
    exploded_display: str | None = None
    exploded_display_set: bool = False
    drawings: tuple[ComponentDrawing, ...] = ()
    _configuration: object | None = field(
        default=None,
        repr=False,
        compare=False,
    )

    def configure(self, *, active, columns, rows, drives=None):
        """Attach rows and optional Parameter drives to this final model."""
        from .configuration import _configure_model
        return _configure_model(
            self,
            active=active,
            columns=columns,
            rows=rows,
            drives=drives,
        )

    def group(self, name):
        """Wrap these assembly occurrences in a real nested native component.

        Parameters:
            name: Native subassembly/browser component name.

        Use when:
            The collection should appear as one named subassembly/browser unit
            in SolidCraft.

        Limits:
            Grouping changes native hierarchy, not placement or relationships.
            Use attach() for mechanical relationships between occurrences.

        Example:
            frame = (left + right).group("Frame")
        """
        grouped = tuple(instance.group(name) for instance in self.instances)
        remap = {
            original.occurrence_id: replacement
            for original, replacement in zip(self.instances, grouped)
        }

        # Direct attachments keep pointing at the same physical Forge
        # occurrence, but use the grouped replacement object when that target is
        # part of this Assembly. Chained attachments remain unsupported by the
        # compiler and are not rebuilt here.
        grouped = tuple(
            replace(
                instance,
                attachment=replace(
                    instance.attachment,
                    target=remap.get(
                        instance.attachment.target.occurrence_id,
                        instance.attachment.target,
                    ),
                ),
            )
            if instance.attachment is not None
            else instance
            for instance in grouped
        )
        remap = {
            instance.occurrence_id: instance
            for instance in grouped
        }

        anchors = tuple(
            (
                anchor_name,
                AssemblyAnchor(
                    target=remap[anchor.target.occurrence_id],
                    reference=anchor.reference,
                    offset=anchor.offset,
                ),
            )
            for anchor_name, anchor in self.anchors
        )
        return replace(
            self,
            instances=grouped,
            anchors=anchors,
        )

    def with_drawing(
        self,
        target,
        *,
        name=None,
        template="iso-a4-part",
        sheet_name="Sheet 1",
        scale=None,
        gap_mm=20,
        views=None,
        properties=None,
        title_block=None,
        title_block_style=None,
        revision=None,
        notes=(),
        dimensions=(),
    ):
        """Add a native technical drawing of one component occurrence.

        Compose the final Assembly first, then select the occurrence the sheet
        documents. Standard views remain native SolidCraft views; optional
        authoring data controls their paper layout, dimensions, notes and title
        information without drawing model-specific graphics in Forge.
        """
        if not isinstance(target, ModelInstance):
            raise TypeError("drawing target must be a component occurrence")
        owned = {instance.occurrence_id for instance in self.instances}
        if target.occurrence_id not in owned:
            raise ValueError("drawing target must belong to this assembly")

        if name is None:
            base = target.name or target.definition.class_name
            name = f"{base} drawing"
        if not isinstance(name, str) or not name.strip():
            raise ValueError("drawing name must be non-empty text")
        name = name.strip()
        if any(drawing.name == name for drawing in self.drawings):
            raise ValueError(f"drawing {name!r} already exists")

        pdf_stem = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-.")
        if not pdf_stem:
            raise ValueError("drawing name cannot produce a safe PDF filename")
        pdf_path = f"drawings/{pdf_stem}.pdf"
        if any(drawing.pdf_path == pdf_path for drawing in self.drawings):
            raise ValueError(f"drawing PDF path {pdf_path!r} already exists")

        if not isinstance(template, str) or not template.strip():
            raise ValueError("drawing template must be non-empty text")
        if not isinstance(sheet_name, str) or not sheet_name.strip():
            raise ValueError("drawing sheet name must be non-empty text")

        if scale is not None:
            if not isinstance(scale, str) or not scale.strip():
                raise ValueError("drawing scale must be non-empty text")
            scale = scale.strip()
        gap = float(gap_mm)
        if not isfinite(gap) or not 0 <= gap <= 1000:
            raise ValueError("drawing gap_mm must be between 0 and 1000")

        if views is None:
            view_rows = ()
        else:
            if not isinstance(views, dict):
                raise TypeError("drawing views must be a mapping")
            allowed_views = {"front", "top", "right", "iso"}
            unknown = sorted(set(views) - allowed_views)
            if unknown:
                raise ValueError(
                    "unsupported drawing view(s): " + ", ".join(unknown)
                )
            if not all(isinstance(value, DrawingView) for value in views.values()):
                raise TypeError("drawing views must contain DrawingView values")
            view_rows = tuple(views.items())

        property_keys = {
            "project",
            "part_number",
            "revision",
            "author",
            "organization",
            "description",
            "license",
        }
        if properties is None:
            property_rows = ()
        else:
            if not isinstance(properties, dict):
                raise TypeError("drawing properties must be a mapping")
            unknown = sorted(set(properties) - property_keys)
            if unknown:
                raise ValueError(
                    "unsupported drawing property keys: " + ", ".join(unknown)
                )
            normalized = []
            for key, value in properties.items():
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        f"drawing property {key} must be non-empty text"
                    )
                normalized.append((key, value.strip()))
            property_rows = tuple(normalized)

        if title_block is None:
            title_rows = ()
        else:
            if not isinstance(title_block, dict):
                raise TypeError("drawing title_block must be a mapping")
            normalized = []
            for key, value in title_block.items():
                if not isinstance(key, str) or not key.strip():
                    raise ValueError(
                        "drawing title block cell names must be non-empty text"
                    )
                if value is not None and (
                    not isinstance(value, str) or not value.strip()
                ):
                    raise ValueError(
                        f"drawing title block {key} must be text or None"
                    )
                normalized.append(
                    (key.strip(), None if value is None else value.strip())
                )
            title_rows = tuple(normalized)

        if title_block_style is not None:
            if title_block_style not in {"built-in", "compact"}:
                raise ValueError(
                    "drawing title_block_style must be 'built-in' or 'compact'"
                )

        if revision is not None and not isinstance(revision, DrawingRevision):
            raise TypeError("drawing revision must be a DrawingRevision")
        note_rows = tuple(notes)
        if not all(isinstance(item, DrawingNote) for item in note_rows):
            raise TypeError("drawing notes must contain DrawingNote values")
        dimension_rows = tuple(dimensions)
        if not all(
            isinstance(item, DrawingDimension) for item in dimension_rows
        ):
            raise TypeError(
                "drawing dimensions must contain DrawingDimension values"
            )

        return replace(
            self,
            drawings=self.drawings + (
                ComponentDrawing(
                    name=name,
                    target_occurrence_id=target.occurrence_id,
                    template=template.strip(),
                    sheet_name=sheet_name.strip(),
                    pdf_path=pdf_path,
                    scale=scale,
                    gap_mm=gap,
                    views=view_rows,
                    properties=property_rows,
                    title_block=title_rows,
                    title_block_style=title_block_style,
                    revision=revision,
                    notes=note_rows,
                    dimensions=dimension_rows,
                ),
            ),
        )

    def with_exploded_view(self, name, *, scale=None, moves=None):
        """Add one native SolidCraft exploded presentation to this Assembly.

        Define exploded views after composing the final Assembly. Use either
        automatic scale mode or explicit occurrence translations.
        """
        if len(self.instances) < 2:
            raise ValueError("exploded view requires at least two occurrences")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("exploded view name must be non-empty text")
        name = name.strip()
        if any(view.name == name for view in self.exploded_views):
            raise ValueError(f"exploded view {name!r} already exists")
        if moves is not None and scale is not None:
            raise ValueError("exploded view uses either scale or explicit moves")

        normalized_scale = None
        if scale is not None:
            if (
                isinstance(scale, bool)
                or not isinstance(scale, (int, float))
                or not isfinite(scale)
                or scale <= 0
            ):
                raise ValueError(
                    "exploded view scale must be a positive finite number"
                )
            normalized_scale = float(scale)

        normalized_moves = ()
        if moves is not None:
            if not isinstance(moves, (tuple, list)) or not moves:
                raise ValueError(
                    "exploded view moves must be a non-empty sequence"
                )
            owned = {instance.occurrence_id for instance in self.instances}
            seen = set()
            result = []
            for item in moves:
                if not isinstance(item, (tuple, list)) or len(item) != 2:
                    raise ValueError(
                        "each exploded move must be "
                        "(model_instance, (dx, dy, dz))"
                    )
                instance, translation = item
                if not isinstance(instance, ModelInstance):
                    raise TypeError(
                        "exploded move target must be a model object"
                    )
                if instance.occurrence_id not in owned:
                    raise ValueError(
                        "exploded move target must belong to this assembly"
                    )
                if instance.occurrence_id in seen:
                    raise ValueError(
                        "one occurrence cannot have two moves in one "
                        "exploded view"
                    )
                if (
                    not isinstance(translation, (tuple, list))
                    or len(translation) != 3
                ):
                    raise ValueError(
                        "exploded move translation must be an XYZ triple"
                    )
                values = []
                for value in translation:
                    if (
                        isinstance(value, bool)
                        or not isinstance(value, (int, float))
                        or not isfinite(value)
                    ):
                        raise ValueError(
                            "exploded move translation must contain fixed "
                            "finite numbers"
                        )
                    values.append(float(value))
                if not any(values):
                    raise ValueError(
                        "exploded move translation must be non-zero"
                    )
                seen.add(instance.occurrence_id)
                result.append((instance.occurrence_id, tuple(values)))
            normalized_moves = tuple(result)

        return replace(
            self,
            exploded_views=self.exploded_views + (
                ExplodedView(
                    name=name,
                    scale=normalized_scale,
                    moves=normalized_moves,
                ),
            ),
        )

    def show_exploded(self, name):
        """Show one named exploded view after the assembly is built."""
        if not isinstance(name, str) or not name.strip():
            raise ValueError("exploded view name must be non-empty text")
        name = name.strip()
        if not any(view.name == name for view in self.exploded_views):
            raise KeyError(
                f"assembly has no exploded view named {name!r}"
            )
        return replace(
            self,
            exploded_display=name,
            exploded_display_set=True,
        )

    def show_assembled(self):
        """Explicitly show the normal assembled placement."""
        return replace(
            self,
            exploded_display=None,
            exploded_display_set=True,
        )

    def with_anchor(self, name, target, reference, *, offset=(0, 0)):
        """Expose one named attachment datum owned by this assembly.

        Parameters:
            name: Public name for the assembly-owned attachment datum.
            target: Component occurrence in this Assembly that owns the real attachment reference.
            reference: Anchor, named component anchor, AnchorFrame or AnchorTopology on target.
            offset: Optional in-plane (u, v) correction passed through when attaching, in mm.

        Use when:
            A mounting/reference name belongs to the meaning of the larger
            assembly rather than to the generic reusable component itself.

        Limits:
            target must already belong to this Assembly. with_anchor() exposes a
            reference; it does not create an attachment by itself.

        Example:
            frame = (left + right).with_anchor("front_mount", left, Anchor.FRONT_TOP_LEFT)
        """
        if not isinstance(name, str) or not name.strip():
            raise ValueError("assembly anchor name must be non-empty text")
        if any(existing == name for existing, _ in self.anchors):
            raise ValueError(f"assembly anchor {name!r} already exists")
        if not isinstance(target, ModelInstance):
            raise TypeError("assembly anchor target must be a model object")
        if not any(instance is target for instance in self.instances):
            raise ValueError("assembly anchor target must belong to this assembly")
        if not isinstance(offset, (tuple, list)) or len(offset) != 2:
            raise ValueError("assembly anchor offset must be an (u, v) pair")
        if not all(isfinite(pv(value)) for value in offset):
            raise ValueError("assembly anchor offset must be finite")
        resolved = _resolve_anchor_reference(target, reference)
        return replace(
            self,
            anchors=self.anchors + (
                (
                    name,
                    AssemblyAnchor(
                        target=target,
                        reference=resolved,
                        offset=tuple(offset),
                    ),
                ),
            ),
        )

    def anchor(self, name):
        """Return one named assembly-owned attachment datum.

        Parameters:
            name: Name previously registered with with_anchor().

        Use when:
            A consumer needs the target/reference pair previously exposed with
            with_anchor() in order to create an attachment.

        Limits:
            The name must resolve to exactly one assembly-owned anchor.

        Example:
            mount = frame.anchor("front_mount")
        """
        matches = [anchor for anchor_name, anchor in self.anchors
                   if anchor_name == name]
        if len(matches) != 1:
            raise KeyError(f"assembly has no unique anchor named {name!r}")
        return matches[0]

    def resolve(self, name):
        """Return one explicitly named occurrence."""
        matches = [instance for instance in self.instances if instance.name == name]
        if len(matches) != 1:
            raise KeyError(f"assembly has no unique object named {name!r}")
        return matches[0]

    def __getattr__(self, name):
        matches = [instance for instance in self.instances if instance.name == name]
        if len(matches) == 1:
            return matches[0]
        raise AttributeError(name)

    def __post_init__(self):
        if not self.instances:
            raise ValueError("assembly must contain at least one model instance")
        if not all(isinstance(item, ModelInstance) for item in self.instances):
            raise TypeError("assembly items must be model instances")

        occurrence_ids = [instance.occurrence_id for instance in self.instances]
        if len(set(occurrence_ids)) != len(occurrence_ids):
            raise ValueError(
                "the same Forge occurrence cannot appear twice in one assembly; "
                "use .copy() for another physical occurrence"
            )

        names = [instance.name for instance in self.instances if instance.name is not None]
        duplicates = sorted({name for name in names if names.count(name) > 1})
        if duplicates:
            raise ValueError(
                "assembly object names must be unique: " + ", ".join(duplicates)
            )

        anchor_names = [name for name, _ in self.anchors]
        duplicate_anchors = sorted({
            name for name in anchor_names if anchor_names.count(name) > 1
        })
        if duplicate_anchors:
            raise ValueError(
                "assembly anchor names must be unique: "
                + ", ".join(duplicate_anchors)
            )
        for name, anchor in self.anchors:
            if not isinstance(anchor, AssemblyAnchor):
                raise TypeError(f"assembly anchor {name!r} is invalid")
            if not any(instance is anchor.target for instance in self.instances):
                raise ValueError(
                    f"assembly anchor {name!r} target is not in this assembly"
                )

        view_names = [view.name for view in self.exploded_views]
        duplicate_views = sorted({
            name for name in view_names if view_names.count(name) > 1
        })
        if duplicate_views:
            raise ValueError(
                "exploded view names must be unique: "
                + ", ".join(duplicate_views)
            )
        owned_occurrences = {
            instance.occurrence_id for instance in self.instances
        }
        for view in self.exploded_views:
            if not isinstance(view, ExplodedView):
                raise TypeError("assembly exploded view is invalid")
            for occurrence_id, _translation in view.moves:
                if occurrence_id not in owned_occurrences:
                    raise ValueError(
                        f"exploded view {view.name!r} references an "
                        "occurrence outside this assembly"
                    )
        if self.exploded_display_set and self.exploded_display is not None:
            if self.exploded_display not in view_names:
                raise ValueError(
                    f"shown exploded view {self.exploded_display!r} "
                    "is not defined"
                )

        drawing_names = [drawing.name for drawing in self.drawings]
        duplicate_drawings = sorted({
            name for name in drawing_names if drawing_names.count(name) > 1
        })
        if duplicate_drawings:
            raise ValueError(
                "drawing names must be unique: " + ", ".join(duplicate_drawings)
            )
        for drawing in self.drawings:
            if not isinstance(drawing, ComponentDrawing):
                raise TypeError("assembly drawing is invalid")
            if drawing.target_occurrence_id not in owned_occurrences:
                raise ValueError(
                    f"drawing {drawing.name!r} target is not in this assembly"
                )

    def __add__(self, other):
        if self.exploded_views or self.exploded_display_set or self.drawings:
            raise ValueError(
                "compose the final assembly before defining presentation state"
            )
        if isinstance(other, ModelInstance):
            return Assembly(self.instances + (other,), self.anchors)
        if isinstance(other, Assembly):
            if (
                other.exploded_views
                or other.exploded_display_set
                or other.drawings
            ):
                raise ValueError(
                    "compose the final assembly before defining presentation state"
                )
            return Assembly(
                self.instances + other.instances,
                self.anchors + other.anchors,
            )
        return NotImplemented

    __or__ = __add__


__all__ = [
    "AssemblyAnchor",
    "ExplodedView",
    "Assembly",
]
