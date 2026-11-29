# Components and assemblies

Use `@component` for one reusable physical part definition. Each placement of
that definition is an occurrence; Forge's public authoring concept for those
objects is `Occurrence`.

Use `Occurrence.copy` to reuse a definition, `Placement` for an explicit
pose and `Occurrence.attach` for semantic component relationships.

Attachment references may be standard `Anchor` values, local
`AnchorFrame` datums, qualified `AnchorTopology` references or named
component/assembly anchors. Retrieve the exact attach API before using offsets,
angles, revolute joints or as-built relationships.

Use `@assembly` when a reusable class composes occurrences. The final
`Assembly` can own hierarchy, assembly anchors, exploded presentation,
configuration and drawing intent without forcing that policy into child
components.

`Occurrence` and `Assembly` are intentional public authoring vocabulary
even though their implementation classes are internal. Exact API lookup
resolves those conceptual names through Forge's release-owned registry.

Saved-design attachment claims should be tested by changing parent geometry and
confirming that native relationships follow without rerunning Python.
