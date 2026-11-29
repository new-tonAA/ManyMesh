# Filtered-boundary real-mesh candidate screen

Status: **the frozen proxy-fidelity gate did not pass.** Two of the three
views had no silhouette-error variation among the candidate sample, so this
screen does not establish useful real-mesh ranking fidelity. It closes this
candidate/view configuration; it does not disprove filtered-boundary scoring
on other meshes or a complete simplification sequence.

## Frozen sample and geometry eligibility

The reused development asset was Poly Haven `crystalline_iceplant`, with the
original 13,094-triangle `reference.obj` as source (SHA-256
`c9dbd3d248ae5a4f0b62c056f05f4cccfc0c792f344f1f00cb8b9a0d2efdcd49`). The
`CornerSimplifier` capture found 21,314 initially legal edge-collapse
candidates. The frozen uniform priority-quantile sample contained these 16
candidate IDs, selected before image scoring:

`10638, 16985, 14860, 12641, 6392, 16821, 1028, 8577, 12968, 8269, 17463, 20461, 16380, 19287, 14391, 21165`.

All 16 passed the geometry-only eligibility gate: each removed exactly two
triangles, preserved the directed boundary, introduced no duplicate,
nonmanifold, orientation-conflict, or degenerate-area faces, and retained a
minimum signed face-normal ratio of at least 0.20. The source had 2,298
boundary edges and zero duplicate faces, nonmanifold edges, orientation
conflicts, or degenerate-area faces.

## Frozen result

The score used a 128x128 orthographic silhouette, 3x supersampling, Gaussian
sigma 0.9, and fixed view angles 0.2, 1.7, and 3.4 radians. The primary
16-frequency spectral proxy selected candidate 10638 in every view. The
original CornerSimplifier priority baseline and the exact sampled-image oracle
also selected candidate 10638; its filtered silhouette SSE was zero, so the
proxy's sampled-oracle regret was 0% in every view.

| View angle | Exact SSE values among 16 candidates | 16-frequency Spearman rho | Gate reading |
| ---: | ---: | ---: | --- |
| 0.2 | 3 unique; range 0 to 0.000240704 | 1.0 | Rank threshold passes, but most candidates are silhouette-equivalent |
| 1.7 | 1 unique; all zero | Undefined | No ranking signal to evaluate |
| 3.4 | 1 unique; all zero | Undefined | No ranking signal to evaluate |

The frozen rule required rho >= 0.60 for all three views, regret <= 5% in each,
and no worse than the priority candidate in at least two views. Regret and the
priority-choice check pass, but two correlations are undefined because every
candidate has identical zero silhouette SSE. The full preregistered gate
therefore does not pass; do not replace the views or candidate sample after
seeing this result.

For each view, the script spent 4.37-4.44 s extracting all candidate scanline
intervals, 134-137 ms on exact filtered raster evaluation, and 27.7-29.3 ms on
16-frequency features. Interval extraction is common to both paths, so these
numbers do not demonstrate an end-to-end speed advantage. The implementation
also uses an orthographic 2D silhouette proxy rather than Filament or a
production rasterizer.

## Interpretation and next decision

This sample is useful as a feasibility result: a legal, exact two-face
collapse pool was generated on an authored mesh, but its priority-quantile
sample barely perturbed the silhouette in two views and the priority baseline
already selected the sampled oracle in all three. There is no demonstrated
image-quality or cost gain. The synthetic-strip result must not be generalized
to authored meshes, and this result does not support a SIGGRAPH contribution.

Close this frozen 16-candidate/three-view screen. A later test would need a new
protocol and asset/view split selected without inspecting image scores, and
must compare a useful number of silhouette-changing legal collapses against
exact redraw and QEM/Corner/meshoptimizer at matched face budgets. Full-color
PSNR, SSIM, and LDR-FLIP through the actual renderer remain necessary before
any geometry-quality claim. Do not score the reserved confirmation pool.

## Reproduction and hashes

Candidate generation used the exact source and CMake files matched against
the WSL checkout. WSL commit was `21cef5a92739edd6d1d751417a2c20efe4ec2a2d`;
the benchmark ran on the Intel Core i7-13700H under WSL2 with Clang 17,
NumPy 2.5.5, and SciPy 1.18.1. This is CPU-only evidence.

```sh
cmake --build /root/ManyMesh-build --target mm_capture_candidates --parallel 2
/root/ManyMesh-build/tools/mmgeo/mm_capture_candidates \
  /mnt/e/ManyMesh/out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/reference.obj \
  /root/ManyMesh-build/filtered-boundary-real-pool-preflight-20261129/crystalline_iceplant_candidates.json
/root/manymesh-metrics/bin/python /mnt/e/ManyMesh/tools/mmgeo/audit_filtered_boundary_candidate_pool.py \
  /mnt/e/ManyMesh/out/filtered-boundary-real-pool-preflight-20261129/crystalline_iceplant_candidates.json \
  --source /mnt/e/ManyMesh/out/polyhaven-matched-face-20261124/crystalline_iceplant/exports/reference.obj \
  --out /root/ManyMesh-build/filtered-boundary-real-pool-preflight-20261129/geometry_preflight.json
/root/manymesh-metrics/bin/python /mnt/e/ManyMesh/tools/mmgeo/evaluate_boundary_candidates.py \
  /mnt/e/ManyMesh/out/filtered-boundary-real-pool-preflight-20261129/crystalline_iceplant_candidates.json \
  --out /root/ManyMesh-build/filtered-boundary-real-pool-preflight-20261129/scores.json \
  --size 128 --scale 3 --candidates 16
/root/manymesh-metrics/bin/python /mnt/e/ManyMesh/tools/mmgeo/analyze_filtered_boundary_candidate_screen.py \
  /root/ManyMesh-build/filtered-boundary-real-pool-preflight-20261129/scores.json \
  /root/ManyMesh-build/filtered-boundary-real-pool-preflight-20261129/geometry_preflight.json \
  --out /root/ManyMesh-build/filtered-boundary-real-pool-preflight-20261129/analysis.json
```

- Candidate capture JSON SHA-256: `d149b241f52093fc118c3728f0da32b6349f688a577e01f51355cfa269dbab04`
- Geometry preflight SHA-256: `c9e110d580e0a90b30fc82a6f78e4b595d9ba5ee7af0c33deb089ca7f4235095`
- Scored candidate receipt SHA-256: `aab75ae1b4ecfb2326a272864d898a5bd5c9cb74c868de85fc6a5e0a26ccbe4d`
- Gate analysis SHA-256: `3e1c7c46bc09cfc849700260acc63d7639964de08c53189230836d75e4ca107f`
- `mm_capture_candidates` binary SHA-256: `cccd84e749503bcefbfbb9acbbff606bb96dd9c17fdf2bee9fd31ddbff1771e2`
- Candidate capture source SHA-256: `23b74541f9488a6583170710d42de56716cbd1aad981485ce0481710702d8a12`
- Capture target CMake SHA-256: `2cf06c074f705d66d3ce7dce0cd5a25e0ea999c5ba5d967a87f8b48f9d5279cc`
- Geometry audit SHA-256: `69946465dd709e3d6296812dc2aa22302201fdcbd6709ae8858adeee6354f46a`
- Scoring script SHA-256: `0ebd72314455f3401469a9767ec1b03c6f80bf7fb8dd36da820e2216857f42ab`
- Analyzer SHA-256: `d76c999063c41c7ae1114956dc66c49274cea4cc78aefd3b77553f12f1a86c27`
- Frozen protocol SHA-256: `0d092e101f336460464699fcfa3d5b7839c4b16c936d910d5f4556b576d8e340`
- Frozen protocol: [FILTERED_BOUNDARY_REAL_CANDIDATE_SCREEN_PROTOCOL_20261129.md](FILTERED_BOUNDARY_REAL_CANDIDATE_SCREEN_PROTOCOL_20261129.md)
- [Raw candidate capture](../../out/filtered-boundary-real-pool-preflight-20261129/crystalline_iceplant_candidates.json)
- [Geometry-only preflight](../../out/filtered-boundary-real-pool-preflight-20261129/geometry_preflight.json)
- [Raw candidate scores](../../out/filtered-boundary-real-pool-preflight-20261129/scores.json)
- [Frozen-gate analysis](../../out/filtered-boundary-real-pool-preflight-20261129/analysis.json)
