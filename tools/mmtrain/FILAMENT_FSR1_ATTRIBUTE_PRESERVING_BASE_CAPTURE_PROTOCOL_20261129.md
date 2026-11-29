# FSR1 attribute-preserving fresh base capture protocol

Status: frozen before any fresh baseline frames are opened. This is a
development capture gate to replace Poly Haven frames whose OBJ serialization
did not preserve the source material and normal records. It does not compare
candidate image quality.

## Frozen inputs

Use the five arms and original full-source references recorded in
`filament_fsr1_two_asset_optimizer_feasibility_20261128_PREFLIGHT_V2.json`.
Use the exact source positions and attributes represented by each OBJ. The
attribute-preserving geometry receipt
`filament_fsr1_attribute_preserving_preflight_20261128_V2.json` must report
`attribute_preserving_geometry_pass`; each arm must contain 32 passing signed
direction pairs. Verify all base-mesh and source-reference hashes before
rendering.

Use the pinned WSL `mm_bench` binary SHA-256
`955adc3f4aebe0c2c9765725dc06d44f9ee50bf0304d5554270103809a41ce31`, Vulkan,
4x MSAA, fixed timestep `0.0166667`, no shadows, and the frozen 12-view camera
files. Render source references at 640x360. Render each base mesh at 320x180
for both the raw postprocess input and the Filament FSR1 EASU/RCAS output at
640x360. Every invocation must use the same pinned renderer and camera rows.

Capture all 12 frames so the renderer output is complete, but read and score
only views 0 through 7. Views 8 through 11 are not opened or used. Save the
command, camera manifest, input hashes, output frame hashes, renderer binary
hash, and timing for every invocation. Use a new non-overwriting output root.

## Gate

For each of the five base meshes, compare the locally evaluated CPU FSR1 model
against the fresh Filament FSR1 frames on training views 0 through 7. Require
mean RGB RMSE <= 0.015, maximum per-view RGB RMSE <= 0.030, and mean Pearson
RGB correlation >= 0.990. Stop before signed candidate capture if any arm
fails. This gate validates output-path parity only; it is not a geometry
quality or performance result.

## Reproduction

Runner: `capture_fsr1_attribute_preserving_base.py`. It writes a receipt under
`tools/mmtrain/` and frames under
`out/fsr1-attribute-preserving-captures-20261129/base_v1/`. The receipt binds
this protocol, runner, preflight receipts, base/source mesh hashes, renderer
binary, camera files, commands, and frame files.
