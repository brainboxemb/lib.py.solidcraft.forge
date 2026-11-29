# Sheet metal

Forge sheet-metal APIs preserve native sheet history. Do not model a sheet
workflow as unrelated solid Booleans when bend/flat-pattern semantics matter.

A closed Sketch can create a sheet body through the reviewed sheet-metal
creation API. Continuation operations such as fold, edge flange, hem, path
flange and perforation require semantic sheet material; an ordinary solid is
not silently reinterpreted as sheet stock.

Open Sketch chains support the qualified contour/path workflows. Exact limits
for chain segments, edge picks, bend controls and symbolic values are
operation-specific; retrieve the relevant API entry before authoring them.

Thickness, bend radius, K-factor and rule ownership should remain in the native
sheet rule unless a public operation explicitly exposes an override.

Qualification should include native sheet-history/flat-pattern evidence where
that behavior is part of the requirement. Matching formed bounds alone is not a
sheet-metal acceptance test.
