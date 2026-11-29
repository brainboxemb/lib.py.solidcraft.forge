# Test ownership matrix

| Boundary / source ownership | Direct tests | Must stop before |
| --- | --- | --- |
| public/frontend OO authoring | `tests/frontend/` | semantic normalization |
| OO authoring -> semantic IR (`scpf.ir.*`, `assembly_ir.py`, scalar IR) | `tests/ir/` | backend/compiler lowering, replay, CAD runtime |
| compiler facade/compatibility orchestration | `tests/compiler/` | backend-owned semantic lowering |
| semantic/persisted IR -> SolidCraft document | `tests/backends/solidcraft/` | replay/native execution |
| semantic/persisted IR -> Mitcad document | `tests/backends/mitcad/` | replay/native execution |
| backend registry/facade | `tests/backends/test_registry.py`, `test_ownership.py` | execution |
| backend document -> replay/binding | `tests/replay/` | geometry/topology claims |
| intentionally horizontal persisted contracts | `tests/contracts/` | real runtime unless the contract explicitly owns it |
| retained pre-Block-A compatibility evidence | `tests/contracts/compatibility/` | new feature ownership; decompose during Block B |
| sketch/configuration/named-feature composition crossing owners | focused domain tests + `integration/` | physical runtime proof |
| assembly/model-object presentation | `integration/assembly/`, `integration/model_objects/` | physical runtime proof |
| CLI/metadata/release/version | `tests/package/` | repository/release CI |
| geometry/topology/native persistence/visual behavior | `models/<id>/` | n/a |

## Boundary rules

`tests/ir/` is the hard authoring -> IR seam. It may inspect semantic nodes,
parameter dependencies, feature/occurrence references and serialization-neutral
identity. It must not import `scpf.backends`, `scpf.compiler`,
`scpf.headless`, `scpf.replay` or the SolidCraft assembly facade.

Backend lowering tests consume IR. Replay tests consume backend documents and
scripted backend responses. A replay fake may validate late binding by returning
arbitrary backend-assigned names/ids, but it never computes geometry or
topology. Replay tests must not import frontend/IR/compiler lowering to
manufacture their input. SolidCraft binding state is owned by replay; Mitcad
keeps its backend-specific binding syntax while proving the same identity
invariant.

`integration/` is only for assertions whose useful contract genuinely crosses
source ownership boundaries. Physical CAD/runtime verification remains with the
model owner.

`contracts/compatibility/` retains historical mixed authoring/IR/backend
evidence so boundary cleanup does not weaken coverage. Block B moved the old
whole-path backend suites here; they are migration evidence, not backend-unit
ownership and not a pattern for new tests.

`tests/backends/` is a hard persisted/constructed-IR -> backend-document seam.
Its ownership guard rejects public authoring imports, frontend normalizers,
runner/assembly facades and compiler-generated test input.
