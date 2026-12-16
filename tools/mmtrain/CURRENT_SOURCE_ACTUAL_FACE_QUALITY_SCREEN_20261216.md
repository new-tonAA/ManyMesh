# Current-source mmgeo actual-face quality screen

Date: 2026-12-16. Decision: **the current 50% ManyMesh cuts lose to
meshoptimizer on all four measured image-quality metrics across this full
14-asset development cohort.** This correction removes eight avoidable
budget-ineligible cases from the earlier six-asset screen. It is not a new
algorithm, held-out confirmation, or GPU performance result.

## Frozen comparison

Use all 14 assets already marked `matched_inputs_ready` in the frozen Poly
Haven screen. Preserve the current-source 50% DAG outputs byte for byte. For
each asset, rebuild preserve-border QEM and meshoptimizer `LockBorder` controls
at that ManyMesh cut's *realized* face count. No assets, cameras, thresholds,
or candidates were selected from these results.

- Reference: byte-pinned normalized full-source OBJ from the existing matched
  input screen. The current raw-OBJ to reference transform was solved from the
  unchanged vertex ordering and accepted only below `1e-6` relative bounding
  diagonal residual and `1e-6` relative singular-value spread.
- Current geometry: existing WSL Debug `mmgeo` cuts from
  `out/current-source-mmgeo-20261215/rerun`; no rebuild or source changes were
  made for this rescore.
- Controls: `fast-simplification` preserve-border QEM and the vendored
  meshoptimizer WASM helper with `LockBorder`, using the actual ManyMesh face
  count for each asset.
- Eligibility: exact same face count for all three meshes; current topology
  logs must show zero non-manifold, duplicate, degenerate, and flipped faces;
  all current and control boundaries must match the source under a one-to-one
  oriented boundary-vertex map within one float32 ULP.
- Images: 12 fixed views, 256x256, four box samples per pixel, grayscale flat
  normals. Metrics are PSNR, SSIM, official LDR-FLIP 1.7 at 67 pixels/degree,
  binary silhouette XOR, and coverage MAE.
- Statistics: per-asset paired differences; 95% percentile bootstrap interval
  over assets, 10,000 draws, seed `20261213`.

All 14 assets passed exact-face, topology, boundary, and coordinate-frame
eligibility. Their realized face counts were 992, 1,020, 1,744, 1,462, 1,060,
1,148, 1,298, 1,380, 922, 1,376, 5,144, 5,562, 5,568, and 4,498.

## Results

Values are current ManyMesh minus the control. Higher PSNR/SSIM and lower
FLIP/XOR/coverage error are better.

| Control | PSNR (dB) | SSIM | LDR-FLIP | Silhouette XOR | Coverage MAE |
|---|---:|---:|---:|---:|---:|
| Preserve-border QEM | -3.825 `[-5.356, -2.023]` | -0.002384 `[-0.007157, +0.003853]` | +0.001519 `[-0.001841, +0.004195]` | +0.000718 `[+0.000031, +0.001253]` | +0.000685 `[+0.000013, +0.001213]` |
| meshoptimizer `LockBorder` | -7.020 `[-9.783, -4.935]` | -0.013273 `[-0.019374, -0.007836]` | +0.005598 `[+0.003328, +0.008087]` | +0.001037 `[+0.000712, +0.001371]` | +0.001038 `[+0.000710, +0.001374]` |

Against QEM, PSNR and silhouette XOR favor QEM with intervals excluding zero;
SSIM and FLIP intervals cross zero. Against meshoptimizer, every interval
excludes zero in the meshoptimizer-favored direction. Current ManyMesh was
better on 0/14 assets for each of the four primary image metrics versus
meshoptimizer. This supports stopping work on the current 50% configuration;
it does not reject a different solver operation or representation.

## Reproduction and independent checks

Run in `ManyMesh-Ubuntu-D` from `/root/ManyMesh`:

```sh
/root/ManyMesh-build/projective-rgb-venv/bin/python \
  /mnt/e/ManyMesh/tools/mmtrain/score_current_source_actual_face_screen.py \
  --root /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125 \
  --screen /mnt/e/ManyMesh/tools/mmtrain/polyhaven_fresh_asset_matched_face_screen_20261125.json \
  --build-receipt /mnt/e/ManyMesh/out/current-source-mmgeo-20261215/rerun/receipt.json \
  --current-cut-root /mnt/e/ManyMesh/out/current-source-mmgeo-20261215/rerun \
  --output /mnt/e/ManyMesh/out/current-source-actual-face-20261216

/root/ManyMesh-build/projective-rgb-venv/bin/python \
  /mnt/e/ManyMesh/tools/mmtrain/verify_current_source_actual_face_screen.py \
  --root /mnt/e/ManyMesh/out/polyhaven-fresh-asset-pool-20261125 \
  --screen /mnt/e/ManyMesh/tools/mmtrain/polyhaven_fresh_asset_matched_face_screen_20261125.json \
  --report /mnt/e/ManyMesh/out/current-source-actual-face-20261216/report.json
```

The independent verifier checked all 14 source/reference hashes, face counts,
the three saved geometries per asset, source-boundary equivalence, per-view
aggregates, paired deltas, and bootstrap intervals. It reported 14 verified
assets and no exclusions. Environment: Python 3.12.3, NumPy 2.3.4, SciPy
1.15.3, scikit-image 0.25.2, Pillow 12.1.1, `flip-evaluator` 1.7,
`fast-simplification` 0.2.0, Node 22.22.1.

Key hashes:

- Current `mmgeo` binary: `bef05d0a3c6ad68cc75a4e5e3583f13c75458c8869733046845beb8b3cb356d5`
- Existing build receipt: `e9e456353e161c47f51506713ed0fb61ff05df60db2a4ebb6326683123fec125`
- Frozen asset screen: `bd5e7b3444124662ebfe3eadde58e20be4029d3795ea09c333ef59af9b7dc5ba`
- Scorer: `a615daa955b16c25f2eacbf40b8c988c674c0e9862e6a27c948fad09816139fc`
- Independent verifier: `ec84be1a0245b219f7bb53f1111c214a16c37a628854e684413add75547316e9`
- Raw report: `a6e037d9689ce5db31f0b2809dd0d51300118be4098698ed34c5a3387af38233`
- Meshoptimizer JS helper: `074f04627ad00372403c98a20ac306626a162f474cc27e5a97806cbc76e03136`

Raw per-view metrics, geometry archives, and PNGs are under ignored
`out/current-source-actual-face-20261216/`. The asset set was previously
exposed during development; this is not independent generalization evidence.
No render GPU time, full application frame time, mobile device, temporal metric,
or human preference was measured. No commit or push was made.
