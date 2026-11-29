# SCPF test architecture

The test tree follows explicit pipeline boundaries. Each direct test owner starts
from one representation and stops before the next owner begins.

```text
Python OO authoring
    -> semantic IR
    -> persisted IR
    -> backend document / logical handles
    -> replay binding / backend-assigned identity
    -> real CAD runtime verification
```

- `frontend/`: public authoring-object behavior before normalization.
- `ir/`: **OO authoring -> semantic IR only**. These tests may construct
  normal Shape/Sketch/Assembly/configuration objects and normalize them, but
  must not import backend lowering, replay or legacy compiler compatibility.
- `compiler/`: compiler facade/orchestration and explicit compatibility
  boundaries; it does not own CAD semantics.
- `backends/`: backend-specific lowering. Tests start from constructed or
  persisted semantic IR and stop at backend documents/logical handles. They do
  not import public authoring constructors, run frontend normalizers, call
  `compile_model()`/`run_script()`, or depend on runtime-assigned ids.
- `replay/`: backend document -> execution/binding mechanics. SolidCraft
  logical handles are bound only from backend results and later commands resolve
  through that table; Mitcad keeps its own transport spelling with the same
  logical-vs-native invariant. Scripted transports may return backend-assigned
  identities but never infer geometry or topology.
- `contracts/`: horizontal contracts that deliberately cross more than one
  owner.
- `contracts/compatibility/`: retained whole-path migration evidence from
  before the explicit pipeline boundaries, including former backend tests that
  begin at authoring/run_script. It remains coverage, not backend ownership;
  do not add new product contracts here. Block D keeps this evidence only as a
  regression net while the normal product path is semantic-only.
- `integration/`: assertions that genuinely require multiple source owners but
  are not runtime geometry qualification.
- `package/`: CLI, metadata, release and version contracts.
- `fixtures/`: substantial inputs and expected machine-comparable data.
- `models/<id>/`: real CAD geometry/topology/persistence/visual qualification.

New tests go to the narrowest owner. Do not add flat `test_*.py` modules at
this directory root. In particular, do not prove an IR contract by compiling it
to SolidCraft/Mitcad: stop at IR and let the backend owner test the next
boundary.

See `OWNERSHIP.md` for the source-to-test map.
