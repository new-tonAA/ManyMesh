# FSR1 appearance-preserving geometry preflight

Status: **geometry-only amendment after a pre-render rejection; no images were
opened.** This stage
reuses the five arm identities, 32 direction vectors, per-direction epsilons,
locked masks, and face lists from the prior preflight. It rebases directions on
the exact vertex positions parsed from each pinned OBJ and preserves all
appearance records during serialization.

## Procedure and stop conditions

- Verify the prior preflight protocol/receipt, all three optimizer receipts,
  the five base OBJ hashes, and the pinned renderer binary hash. Preserve the
  original artifacts without editing them.
- Parse each base OBJ. Require its face indices and order to match the frozen
  face array. Use the exact parsed base positions; the old direction archive
  differs by up to 5e-10 due to 9-significant-digit serialization.
- For each of the five arms and 32 frozen directions, start with the frozen
  epsilon. Recheck both serialized signs from the exact template positions.
  If needed, shrink epsilon with a deterministic bracketed search until both
  signs have normal ratio >= 0.200001, without going below 0.0001 source
  radii. Do not relax the 0.20 normal floor. Record original and adjusted
  epsilon plus the geometry outcomes. Generate symmetric variants
  `base_positions +/- adjusted_epsilon * direction`. Preserve face order,
  UV indices, material libraries, and material selection. Recompute flat
  per-face normals from the moved positions. Copy the referenced MTL next to
  each OBJ. Hash every output and sidecar.
- Re-read every serialized OBJ and verify exact locked positions, exact face
  indices/order, finite positions/normals, displacement <= 0.001 source radii,
  and oriented face-normal ratio >= 0.20 for both signs. Retain all rows and
  reject the arm if any of its 32 symmetric pairs fails.
- Do not render or inspect images at this stage. Only a complete five-arm pass
  permits fresh paired base/reference captures and a new attribute-preserving
  derivative gate.

This is a corrected geometry/serialization eligibility check. It is not
derivative, quality, generalization, or performance evidence.

## Artifacts

Runner: [`preflight_fsr1_attribute_preserving_geometry.py`](preflight_fsr1_attribute_preserving_geometry.py)
Receipt: [`filament_fsr1_attribute_preserving_preflight_20261128_V2.json`](filament_fsr1_attribute_preserving_preflight_20261128_V2.json)
Variants: ignored local `out/fsr1-attribute-preserving-preflight-20261128-v2/`.

The first geometry-only execution stopped on a serialized normal ratio of
0.1999995 after rebasing on exact template positions. Its partial variants and
rejection are preserved under `out/fsr1-attribute-preserving-preflight-20261128/`;
no renderer was invoked and no images were read.
