# Parameters and symbolic relationships

Keep editable design intent symbolic.

Lower-case numeric class fields are normal model parameters. Forge
`Parameter`/Expression values and symbolic helpers can flow through supported
geometry and feature operations into native CAD relationships.

Use `half()`, `midpoint()` and `cadmath` for supported symbolic-safe math.
Use exact API lookup for `Parameter`, `Placement`, `cadmath` and helpers
before assuming ordinary Python math will preserve a dependency.

`X`, `Y` and `Z` expose bound-relative placement selectors such as
MIN/CENTER/MAX where the relevant API accepts them.

`pv()` intentionally extracts a concrete Python value. Use it only when the
relationship is meant to stop being a native editable dependency.

A model that claims editability should be qualified by changing the saved
native parameter and checking that dependent geometry/history follows without
rerunning the Forge source.
