# Independently validated global-root screen — 2026-12-05

## Decision

**Closed as a contribution candidate.** A research-only global parent can
recover the armchair cut to the same geometry as a matched meshoptimizer cut,
but it does not lower measured GPU cost and it is rejected at the requested
50% budget on the bronze ray and Chinese cabinet because the independently
checked parent would change the source boundary/topology contract. This is a
representation diagnostic, not a SIGGRAPH method or a mobile result.

## Frozen comparison

- Inputs: the existing PolyHaven development assets `chinese_armchair`,
  `bronze_ray_statue`, and `chinese_cabinet`, imported by the current `mmgeo`
  Assimp path.
- Candidate: the ordinary cluster DAG plus `--global-root 1` at a 50% target.
  The global parent uses the whole source mesh and the ordinary geometric
  simplification objective. It is installed only after an independent check
  for duplicate, degenerate, flipped, non-manifold, boundary-count, minimum
  triangle-quality, and exact boundary-edge preservation constraints.
- Control: exact-face meshoptimizer from the same imported source, with the
  same area-weighted normals.
- Raster: 256x256, three fixed eyes, 4x MSAA, 16 frames, three timing batches.
  Hardware is Intel Iris Xe / D3D12, driver `31.0.101.4502`. The harness is
  an offscreen draw calibration, not a complete-frame or phone measurement.

## Results

| asset | requested faces | global parent | eligibility | result |
|---|---:|---|---|---|
| Chinese armchair | 1,337 | installed, one root | pass | identical to meshoptimizer on all reported image metrics; 0.12620 vs 0.12661 ms p50 GPU (-0.33%) |
| bronze ray | 922 | rejected | fail | ordinary DAG retained five roots; no global-parent quality result |
| Chinese cabinet | 7,834 | rejected | fail | ordinary DAG retained 60 roots; no global-parent quality result |

The accepted armchair pair measured 39.1457 dB mean PSNR, 0.996912 SSIM,
0.0078751 LDR-FLIP, and 0.0005391 silhouette XOR for both meshes. The small
timing difference is far below the preregistered 5% cost gate. The rejected
assets remain visible as budget/eligibility failures rather than being ranked
as image-quality wins or losses.

## Reproduction

```text
mmgeo geometry.obj --mode dag --levels 10 --ratio 0.5 \
  --target-ratio-cut 0.5 --cluster-verts 128 --cluster-tris 128 \
  --dag-group 8 --tier balanced --split-charts 1 \
  --attribute-qem 1 --corner-seam 1 --quality-gate 1 --global-root 1 \
  --dump-format ply --write-dag 1 --write-json 1
```

The armchair quality receipt is `out/global-root-armchair-final-20261205/multiview.json`.
The final graph receipts are under `out/global-root-{armchair,bronze-final,cabinet-final}-20261205/`.
These generated outputs are ignored; the command and source hashes are the
reproducible record.

## Limits and next decision

The global parent is useful as a negative control: a shared whole-mesh parent
can remove the local-boundary quality deficit on one asset, but the result is
either identical to the strong baseline or ineligible on the other assets.
There is no measured Pareto improvement, no held-out confirmation, no complete
frame timing, and no mobile evidence. Keep the implementation as a research
switch only; the next candidate must change the hierarchy objective or cost
model rather than add another global-parent toggle.
