# SCPF test architecture

The test tree follows the semantic ownership boundaries in `cadlib/src/scpf/`
while keeping horizontal compiler contracts separate from domain unit tests.

- `frontend/`: public authoring-object contracts.
- `ir/`: semantic IR values, normalization and serialization unit tests.
- `compiler/`: compiler-owned compatibility/lowering orchestration.
- `backends/`: backend-specific lowering contracts split by backend domain.
- `contracts/`: horizontal authoring -> IR -> backend -> replay contracts.
- `replay/`: replay, binding, phase and transport mechanics.
- `integration/`: assertions that genuinely span source ownership domains.
- `package/`: CLI, metadata, release and version contracts.
- `fixtures/`: substantial inputs and expected machine-comparable data.
- `models/<id>/`: real CAD geometry/topology/persistence/visual qualification.

See `OWNERSHIP.md` for the source-to-test map. New tests go to the narrowest
owning domain; do not add flat `test_*.py` modules at this directory root.
