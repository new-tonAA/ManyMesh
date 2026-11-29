# Final-AA screen for a same-child parent alternative

Status: **frozen before rendering or image scoring.** This is a one-asset
development feasibility screen for a discrete parent-choice mechanism. It is
not a novelty result or a SIGGRAPH contribution claim.

## Question and mechanism

For one exact ManyMesh cut, does replacing an existing parent with an already
audited, same-child parent from a second group-size build improve output from
Filament's final half-resolution 4x-MSAA plus FSR1 EASU/RCAS pipeline at exactly
the same face count and boundary? The only tested distinction is FSR1-conditioned
choice among legal alternative parent surfaces. Multi-parent patch composition
and consistent boundaries are established by Batched Multi-Triangulation and
recent clustered-HLOD work; their existence does not make this choice novel.
See [Batched Multi-Triangulation](https://vcg.isti.cnr.it/publication/2005/CGGMPS05/)
and [Construction of clustered HLOD with As-Simplified-As-Possible boundaries](https://onlinelibrary.wiley.com/doi/10.1111/cgf.70380).

## Frozen geometry pair

- Asset: repository `shapes` scene; full source is 73,728 triangles.
- Baseline cut: group-2 native cut, 321 patches and 40,550 triangles.
- Alternative: replace only group-2 node 1622 with group-8 node 1597. Both
  parents cover the same two source leaves and reference the same direct child
  regions. Each parent has 140 triangles, equal bounds within 2e-5, and the
  same oriented boundary signature.
- The pair was identified in the 2026-11-16 geometry-only alternative audit.
  That audit reported the lower accumulated-error value for group 8 but found
  zero reduction in whole-cut maximum screen error because another node
  remained the bottleneck. This screen does not search additional parent pairs.
- The full-cut geometry audit verified exact-once leaf coverage, identical
  40,550-face budget, exact directed boundary equality, and identical global
  topology diagnostics between the native and replacement cuts. Both inherit
  154 degenerate and 156 nonmanifold triangles/edges in the assembled scene;
  this screen makes no claim that either cut is globally manifold.
- The prepared OBJ files use the source scene's MTL and preserve per-corner
  normals and UVs. The original full-detail source OBJ is the image reference.

## Frozen render and scoring protocol

- Renderer: exact-current-source WSL Debug `mm_bench`, Vulkan API. The build
  selected Mesa llvmpipe CPU software; no hardware GPU claim is permitted.
- Output: 640x360, 4x MSAA, no shadows, same source MTL/materials, same fixed
  camera for every arm at each view.
- Views: eight azimuths `2*pi*i/8`, `i=0..7`, around target `(0,3,-4)` at
  radius `14.5553688348`, with zero camera elevation. Do not replace views.
- Per view, render the source at full-resolution 4x MSAA as reference; render
  both matched cuts at full-resolution 4x MSAA as a cross-operator diagnostic;
  render both cuts at fixed half-resolution with Filament FSR1 EASU+RCAS for
  the primary comparison.
- Metrics against the paired source reference: PSNR, SSIM, LDR-FLIP, and
  silhouette XOR. Primary deltas are alternative minus native under FSR1;
  report all eight views and equal-weight means. Also report the full-resolution
  MSAA deltas and the FSR-minus-full-resolution operator interaction.
- Advance only if the alternative's FSR1 mean PSNR improvement is at least
  0.25 dB, at least 6/8 views improve, the worst view is no worse than -0.10 dB,
  mean SSIM delta is at least -0.001, and mean FLIP delta is at most +0.0001.
  These practical margins are inherited from the earlier frozen FSR1 swap
  screen. Failure closes this parent pair and the current one-asset branch;
  it does not prove all parent-choice mechanisms fail.
- Per-process wall times are diagnostic only. This llvmpipe capture cannot
  support GPU-time, mobile, or end-to-end construction-cost claims. Even a
  pass would require a fresh multi-asset development protocol with strong
  matched-face QEM and meshoptimizer controls before any confirmation scoring.

## Geometry reproduction

```powershell
python tools/mmgeo/prepare_shared_parent_fsr1_variants.py `
  out/mixed-group-frontier-20261117/shapes.json `
  --out-dir out/shared-parent-fsr1-20261129
python tools/mmgeo/audit_mixed_group_cut_geometry.py `
  --mixed-json out/shared-parent-fsr1-20261129/alternative.json `
  --native-ply out/targetbudget-heldout-20261116/rep-01/shapes-g2/selected_ratio_0.55.ply `
  --output-ply out/shared-parent-fsr1-20261129/alternative.ply `
  --output-json out/shared-parent-fsr1-20261129/alternative_geometry_audit.json
python tools/mmgeo/export_shared_parent_cut_obj.py `
  assets/models/shapes/shapes.obj `
  out/targetbudget-heldout-20261116/rep-01/shapes-g2/selected_ratio_0.55.ply `
  --out out/shared-parent-fsr1-20261129/native.obj
python tools/mmgeo/export_shared_parent_cut_obj.py `
  assets/models/shapes/shapes.obj out/shared-parent-fsr1-20261129/alternative.ply `
  --out out/shared-parent-fsr1-20261129/alternative.obj
```

## Frozen input and implementation hashes

- Source OBJ SHA-256:
  92fe720cb17e3419b381bac9f364697cd0502c101138b308d493dd9a01e2780f.
- Source MTL SHA-256:
  1fa055e557872c72465f7d937aeb24d938a329820bd48a31e163e73e8d7785e5.
- Native cut PLY SHA-256:
  dbb5480d1821e0f306ad6634880917db769867040904286fbf7e98834403a388.
- Alternative cut PLY SHA-256:
  4872347549b900b226f92e32af8edf12f7bdbbe228573f7d7d9a9aa632f580fa1.
- Native OBJ SHA-256:
  28b2d51caa598f5d880066fb6362696fe5f835f65af7800c5f2719ee6c579dab.
- Alternative OBJ SHA-256:
  650ea0e5afe03d9b38c2f85edab0a7bfba0607895c8a79ea2a7b9225e5584e87.
- Group-2 graph / MMB SHA-256:
  6e3cab1505e05685bb6fc677f06344a3673ddac721d067fe944d39d5d92c2b77 /
  086808003e8a73a2a4da04f953d131310ee9b4375a91214a9930e9b49ce2be64.
- Group-8 graph / MMB SHA-256:
  8b36ac6da9bd3508a90687191ec4dbc67f2c8c5e6e7405bbcb0ba765d8e7a85a /
  754faf35d8e70a8cc202796f1ad38f04e95ba7b79994eb4243958f96fff1403a.
- Parent-alternative geometry audit SHA-256:
  2b55a2f98ed33e34e43c3082a21f3339e0f278cb194398c36e503e949f1190ea.
- mm_bench binary SHA-256:
  23e48b3fb27e2f771ceeae7b9e22dc4ebaeea729afef86f406bac847920ec1a4.
- Renderer source commit: 825fd6c1dfdf90ae937d0dfafe3e9f308d762d3d;
  samples/mm_bench.cpp SHA-256:
  6089a1857b26e58fa331c73fc90166675e6da3fcb70a4964d60b8e572f980362.
- Metrics environment: NumPy 2.5.5, SciPy 1.18.1, scikit-image 0.26.0,
  Pillow 13.0.0, flip-evaluator 1.7.
- Variant-preparation script SHA-256:
  93559d6871881ce7c7ecee47e410513a93c65f65af7800c5f2719ee6c579dab.
- PLY-to-OBJ material-preserving exporter SHA-256:
  84bc9793632205107d7859bf60633b9def32850b631bd2a188283e8811be72fa.
- FSR1 render-and-score runner SHA-256:
  32992946e9544359b7f18d34d08dda81434e0b70aa3e8722dab89c1941104eba.

## Frozen renderer command

Run under `ManyMesh-Ubuntu-D` with the metrics venv and hash-checked binary:

```sh
/root/manymesh-metrics/bin/python /mnt/e/ManyMesh/tools/mmgeo/run_shared_parent_fsr1_screen.py \
  --bench /root/ManyMesh-current-build/samples/mm_bench \
  --source-checkout /root/ManyMesh-current \
  --source /mnt/e/ManyMesh/assets/models/shapes/shapes.obj \
  --native /mnt/e/ManyMesh/out/shared-parent-fsr1-20261129/native.obj \
  --alternative /mnt/e/ManyMesh/out/shared-parent-fsr1-20261129/alternative.obj \
  --out /mnt/e/ManyMesh/out/shared-parent-fsr1-20261129/render
```
