# Replay identity fixture

This fixture starts at the SolidCraft backend-document boundary.

It deliberately uses Forge logical handles `$component` and `$copy`.
Replay tests provide scripted backend results whose native identities are
different strings, then require later commands to receive those returned
values.

No frontend authoring, IR normalization, backend lowering, geometry or topology
is executed by this fixture.
