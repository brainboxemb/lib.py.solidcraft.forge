# Engineering drawings

Drawings are final-design presentation intent layered on a completed part or
assembly.

Use the reviewed `with_drawing` APIs plus `DrawingView`,
`DrawingDimension`, `DrawingNote` and `DrawingRevision` to describe native
SolidCraft drawing content.

Views use paper-space placement and optional qualified display/scale controls.
Dimensions should reference model geometry using the supported public drawing
selectors rather than drawing arbitrary graphics in Python.

A reusable component should not acquire one application's title block,
revision, notes or sheet layout merely because a downstream assembly/document
needs them.

Drawing acceptance is visual/native-sheet evidence in addition to Python
compilation. Use exact API lookup for current drawing constructors and
with_drawing signatures.
