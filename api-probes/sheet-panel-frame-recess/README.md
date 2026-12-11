# Sheet panel frame recess

Diagnostic for Forge #73 and Docker runtime #52. The native commands are the retained resolved 0.57.0 qualification replay, with the circle centre corrected from world-like XY (0, 37.5) to native panel-local XY (12.875, 37.5), plus sketch inspection and final measurement. The face index and pick are from the observed exact replay, not predicted in the SCPF backend. Run as one native CLI document without intermediate reopen.

SolidCraft #30160 preserves sheet-panel sketch frames in saved models starting with 0.60.2. The 0.61.0 saved frame for F2:bottom:l3 has origin (-12.875, 0, -16.125), with +X and +Y axes. Expected physical circle centre is (0, 37.5, -16.125), diameter 12.5, one closed sheet-metal body, volume 19153.155812273144 mm³ and centre of mass (0, 125.70078957355939, -10.834647524029249) within the owner-local native expectations. Inspect the retained results, not just command success.

The companion physical owner exercises normal SCPF phased replay on the same candidate runtime. The two paths together can prove the intended geometry is preserved across the save/reopen boundary; this probe does not establish parity for arbitrary sheet or sketch frames and is not a permanent public API extension. Do not merge candidate image pins or change the existing native attachment semantics.
