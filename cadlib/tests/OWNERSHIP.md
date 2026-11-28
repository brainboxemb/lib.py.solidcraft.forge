# Test ownership matrix

| Source ownership | Direct tests | Cross-domain / runtime |
| --- | --- | --- |
| `scpf.frontend.*` | `tests/frontend/` | `integration/`, `contracts/`, selected model owners |
| `scpf.ir.*`, `scalar_ir.py`, `assembly_ir.py` | `tests/ir/` | `contracts/`; no CAD runtime for pure IR |
| `scpf.compiler.*` | `tests/compiler/` | `integration/`, selected model owners |
| `scpf.backends.solidcraft.*` | `tests/backends/solidcraft/` | `contracts/`, SolidCraft model owners |
| `scpf.backends.mitcad.*` | `tests/backends/mitcad/` | `contracts/`, qualified Mitcad owners |
| backend registry/facade | `tests/backends/test_registry.py`, `test_ownership.py` | runner integrations |
| `headless.py` / replay transport | `tests/replay/` | `contracts/test_replay_contract.py`, selected owners |
| sketch/configuration/named-feature composition | focused domain tests + `integration/` | selected owners |
| assembly/model-object presentation | `integration/assembly/`, `integration/model_objects/` | selected owners |
| CLI/metadata/release/version | `tests/package/` | repository/release CI |

`integration/` is only for assertions whose useful contract crosses source
ownership boundaries. Backend-native command assertions belong to the backend
owner. The horizontal `contracts/` suite starts and stops at explicit pipeline
boundaries and stays separate from domain unit tests.
