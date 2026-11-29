# FSR1 OBJ attribute-preservation identity preflight

Status: **frozen before capture.** This is a serialization parity gate, not an
optimizer or quality experiment. It tests whether rewriting only mesh vertex
positions, while retaining UV/material records and updating per-face normals,
reproduces the renderer output of each existing Poly Haven base mesh.

## Frozen checks

- Use the three pinned 6,546-face `crystalline_iceplant` base OBJ files from the
  two-asset preflight. For the identity capture, use the exact positions parsed
  from each base OBJ and keep its face indices/order unchanged. The frozen
  direction archive rounds positions to 9 significant digits, by up to
  5e-10; add later perturbations to the exact template positions, not those
  rounded archive positions.
- Copy `vt`, `mtllib`, `usemtl`, and all other non-geometry OBJ records. Rebuild
  each `vn` from the corresponding face winding. Copy each referenced MTL next
  to the generated OBJ and preserve its material name/content.
- Capture each identity rewrite with the pinned `mm_bench` Vulkan renderer at
  320x180 and 4x MSAA using the original 12-view orbit, so the first eight
  camera poses match the frozen training set exactly. Only read, hash, or
  calculate image metrics for views 0 to 7. Do not open or score views 8 to 11.
- Compare each rendered image against the retained base input capture using
  exact pixel equality, mean/max RGB RMSE, and image hashes. All three arms
  must be pixel-identical on all eight views. A failure blocks any optimizer
  rerun until the serializer/import path is understood.
- Verify the serialized vertex positions and face list exactly match the
  frozen geometry and that the recomputed per-face normals differ from the
  original normals by no more than 1e-7 in any component at identity.

This gate addresses a discovered confound in the prior Poly Haven derivative
and optimizer runs. It does not establish an optimizer result or a paper claim.

## Reproduction

The serializer is
[`obj_position_preserving_attributes.py`](obj_position_preserving_attributes.py);
the runner is
[`verify_fsr1_obj_attribute_preservation.py`](verify_fsr1_obj_attribute_preservation.py).
Its receipt is
[`filament_fsr1_obj_attribute_preservation_identity_20261128.json`](filament_fsr1_obj_attribute_preservation_identity_20261128.json),
with raw captures under ignored `out/fsr1-obj-attribute-audit-20261128-v3/`.
An initial geometry-only attempt stopped before rendering because it used the
rounded direction archive as its identity input; that pre-capture rejection is
preserved under `out/fsr1-obj-attribute-audit-20261128/`. A second attempt
rendered an eight-view orbit whose poses differed from the frozen 12-view
orbit; its camera-manifest check stopped before opening any images. Preserve
that attempt under `out/fsr1-obj-attribute-audit-20261128-v2/`.
