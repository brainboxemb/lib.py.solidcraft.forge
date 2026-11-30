# Compiler tests

Own the small backend-neutral compiler facade: public validation, semantic
dispatch and orchestration boundaries. Backend-native command contracts belong
under `../backends/`.

The retired legacy Shape compiler, CSG/sketch compatibility lowering and
`legacy_features/` package are intentionally absent. Tests here guard that the
normal compiler cannot grow a second frontend-to-command path again.
