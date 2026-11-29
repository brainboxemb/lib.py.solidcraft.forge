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
| trusted model source loading and runner orchestration | `tests/runner/` | frontend semantics and backend-owned lowering |
| intentionally horizontal persisted contracts | `tests/contracts/` | real runtime unless the contract explicitly owns it |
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

`tests/runner/` owns trusted source-root selection, local import isolation and the
thin `run_script()` orchestration facade. It may use public authoring objects to
exercise execution wiring, but reusable-model reflection/factory semantics are
owned by `tests/frontend/` and backend lowering remains under `tests/backends/`.

`integration/` is only for assertions whose useful contract genuinely crosses
source ownership boundaries. Physical CAD/runtime verification remains with the
model owner.

The former `tests/contracts/compatibility/` migration shadow is retired.
Historical whole-path comparisons must not be reintroduced. Retained
compatibility behavior belongs to a named source owner, or to a small explicit
horizontal contract in `tests/contracts/` when no single source layer can own
the invariant yet.

`tests/backends/` is a hard persisted/constructed-IR -> backend-document seam.
Its ownership guard rejects public authoring imports, frontend normalizers,
runner/assembly facades and compiler-generated test input.
