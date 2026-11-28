# Layered semantic-IR contract tests

This directory tests the horizontal boundaries of the Forge compiler pipeline.
It is intentionally separate from the domain-oriented unit tests under
`cadlib/tests/ir/` and from physical CAD owners under `models/<id>/`.

## Boundaries

1. `test_authoring_to_ir.py` executes a trusted Python authoring fixture and
   stops after semantic normalization. A failure belongs to frontend/normalizer
   semantics.
2. `test_ir_serialization.py` proves the versioned JSON boundary itself:
   deterministic output, round-trip stability, typed scalar preservation and
   fail-closed behavior.
3. `test_backend_lowering.py` starts from persisted IR and calls each backend
   directly. It does not execute the authoring fixture, so changes here are
   backend-contract changes rather than frontend changes.
4. `test_replay_contract.py` starts from a persisted SolidCraft document and
   uses a strict scripted transport. It proves sequencing/transport only; it
   never derives geometry or topology.
5. Real CAD geometry, topology, persistence and visual evidence stay in the
   normal model-owner qualification.

Large source inputs and expected IR/backend documents live under
`cadlib/tests/fixtures/`. Python test modules contain orchestration and focused
assertions rather than embedded golden documents.

Shared OO behavior is tested as a type/subTest matrix when the contract is
genuinely common. Type-specific semantics remain in focused frontend/IR tests;
the matrix is not a substitute for those tests.
