# SCPF package-owner tests

This directory contains tests owned by the public `cadlib` package and its
direct source dependencies.

Tests that require a physical CAD fixture belong with that model owner. Generic
repository capability tests belong with their module. Historical migration
fixture lists are retained only under `docs/legacy/` and are not an active
test backlog.

## Layered compiler contracts

`contracts/` owns horizontal compiler-boundary tests and documents what each
layer includes/excludes. `fixtures/` contains the separate Python inputs and
persisted IR/backend outputs used by those tests.

Domain unit tests remain where their semantic owner is clearest. Physical CAD
geometry/topology/visual verification remains with the corresponding
`models/<id>/` owner rather than being duplicated in these fixtures.

