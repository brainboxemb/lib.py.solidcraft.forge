# Features and native history

Forge distinguishes solid geometry from native CAD feature intent.

Use reviewed feature operations such as holes, fillets, chamfers, shells,
patterns and the plastic-feature families when their semantics match the
design. Retrieve the exact API entry for current selectors, defaults and
limits.

A feature may be named through `feature(...)` when the final design needs
stable Forge identity for suppression/configuration. The scope represents one
real terminal CAD history operation; helper Sketch/profile construction belongs
outside that scope.

Use `Shape.export_feature(...)` only where its lower-level contract is
actually required. Components can publish named feature identity and an
occurrence can reference it through `Occurrence.feature(...)`.

Feature patterns should reference the authored source feature where the API
supports that contract instead of duplicating geometry in Python loops.

Native-history claims require history evidence, not only matching final bounds.
