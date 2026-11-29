# FSR1 candidate OBJ attribute-preservation audit

Status: **found a rendering-input mismatch that invalidates the Poly Haven
derivative and optimizer conclusions.** The original raw captures and receipts
are retained unchanged. The CPU loss calculations reproduce correctly, but
they compare different OBJ appearance inputs for the crystalline_iceplant base
and candidates.

## Evidence

The frozen Poly Haven base meshes each contain 3 texture coordinates, 6,546
per-face normals, 6,546 faces, `mtllib neutral.mtl`, and `usemtl neutral`. The
material defines diffuse reflectance `Kd 0.5 0.5 0.5`. The signed direction
variants and both optimizer runners serialized candidates as only `v` and `f`
records; their rendered candidates therefore omitted all texture coordinates,
normals, and the material reference. The identity mesh had the same vertex
positions and face indices, but it was not the same renderer input.

The original face normals were verified to be one normal per face, aligned to
the winding-derived geometric normal: mean dot product was at least
0.999999999997 for all three arms, and the maximum component difference was
below 5e-10. This makes it feasible to preserve UV/material records and
recompute the per-face normals after vertex updates.

The Thingi10K base meshes contain only `v` and `f` records, matching the old
candidate writer. Its two training-loss decreases are not affected by this
specific attribute omission. For crystalline_iceplant, however, the apparent
3.32x to 3.35x training-MSE regressions cannot be attributed to the geometry
update: material and normal inputs changed at the same time. The separately
reported Poly Haven derivative-estimator pass is also invalid for the base
geometry because its signed probes were rendered without the base mesh's
normals/material. The later probe-span diagnostic reused that same invalid
capture family and is likewise uninterpretable for Poly Haven.

This audit does not prove that preserving the attributes will make either
optimizer pass. It shows the existing receipts are insufficient to decide.
Re-run the Poly Haven parity, derivative, and all-arm training gates with
attribute-preserving candidate OBJ serialization before making a cross-asset
optimizer decision. Do not inspect any reserved confirmation assets.

## Base replay follow-up

A zero-displacement rewrite was next compared with a fresh render of each raw
base OBJ. All three identity rewrites matched their fresh raw-base renders
pixel-for-pixel on all eight training views. However, the new raw-base replay
did not reproduce the retained `crystalline_iceplant` meshoptimizer and QEM
base captures at views 2 to 7 (mean RGB RMSE 0.0019 to 0.0022); the ManyMesh
captures matched. The fresh replay and identity rewrite matched each other,
so this does not point to the new serializer as the source of that discrepancy.
The cause of the retained-frame mismatch is unresolved. Refresh the full-source
references and all three base-arm inputs in one paired renderer run before any
further candidate loss comparison. See the
[base replay result](FILAMENT_FSR1_OBJ_ATTRIBUTE_BASE_REPLAY_RESULT_20261128.md)
and [machine receipt](filament_fsr1_obj_attribute_base_replay_20261128.json).

## Reproduction evidence

- Base ManyMesh: `out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/manymesh.obj`, SHA-256 `7789583b17436746330cc2b0e639250a464567530afe8f1a35ab4d4e3affb07f`.
- Base meshoptimizer: `out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/meshoptimizer_lock_border.obj`, SHA-256 `16d221a3f69d04db47b670e87a0f59286cad06af4f1e1bfe5ae31c20c902bea1`.
- Base QEM: `out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/qem_preserve_border.obj`, SHA-256 `07e1459b62ff31f3203336395f2aad19f8246e944c2b7a50d1439bd3b1447380`.
- Candidate writing implementations: `preflight_fsr1_two_asset_optimizer_feasibility.py`, `capture_fsr1_two_asset_direction_gate.py`, `run_fsr1_two_asset_training_optimizer_gate.py`, and `diagnose_fsr1_probe_span_update.py`.
- Raw optimizer receipts remain at `filament_fsr1_two_asset_optimizer_feasibility_20261128_DERIVATIVE_GATE.json`, `filament_fsr1_two_asset_optimizer_feasibility_20261128_TRAINING_GATE_V2.json`, and `filament_fsr1_probe_span_update_diagnostic_20261128.json`.
