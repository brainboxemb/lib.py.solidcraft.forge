# Replay tests

Own backend-document -> execution/binding mechanics.

SolidCraft replay uses logical `$...` handles in backend documents and binds
them only from backend results during execution. Tests deliberately return
native ids/names different from those logical handles and prove that later
commands resolve through the binding table across replay phases/checkpoints.

Mitcad keeps its backend-specific `$mitcad_bind` document spelling, but follows
the same invariant: logical binding names are not native ids and later commands
receive only values returned by Mitcad queries.

Scripted transports may return explicit fixture responses but never compute
geometry or topology. Tests in this directory must not manufacture input through
frontend authoring, IR normalization or backend lowering. Horizontal persisted
backend-document contracts remain in `../contracts/`.
