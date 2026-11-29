# FSR1 base OBJ replay audit

Status: **frozen before the replay captures.** The preceding identity audit
found that exact base OBJ renders do not match some earlier retained base
captures, even though a zero-displacement attribute-preserving rewrite matches
the fresh render. This audit reproduces that observation with command and image
hashes.

For each 6,546-face `crystalline_iceplant` base OBJ, render with the pinned
`mm_bench` binary, original 12-view camera orbit, 320x180 resolution, and 4x
MSAA. Compare only training views 0 to 7 against both the retained zero-
displacement identity capture and the earlier base input capture. Record the
camera, command, mesh, and image hashes plus exact pixel equality and RGB RMSE.
Do not read views 8 to 11. This is a renderer-input reproducibility audit, not
an optimizer or image-quality comparison.

## Artifacts

Runner: [`replay_fsr1_obj_attribute_base.py`](replay_fsr1_obj_attribute_base.py)
Receipt: [`filament_fsr1_obj_attribute_base_replay_20261128.json`](filament_fsr1_obj_attribute_base_replay_20261128.json)
Raw captures: ignored local `out/fsr1-obj-attribute-audit-20261128-v5/`.
