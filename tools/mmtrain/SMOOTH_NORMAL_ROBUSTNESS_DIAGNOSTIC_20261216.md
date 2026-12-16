# Smooth-normal robustness diagnostic: frozen 14-asset screen

Status: **completed; the negative quality result is robust to this shading
change.** This is an evaluation sensitivity check, not an algorithm candidate
or a new asset study.

## Question

Does the current-source ManyMesh versus meshoptimizer image-quality ordering
depend on the earlier flat-face-normal shading diagnostic? Re-render the same
full-source references and exact-face candidates with area-weighted vertex
normals recomputed independently from each mesh. No geometry, camera, metric,
threshold, or asset is changed.

## Frozen protocol

- Input set: all 14 assets and exact face counts from
  `CURRENT_SOURCE_ACTUAL_FACE_QUALITY_SCREEN_20261216.md`; use its raw geometry
  archives and pinned normalized full-source OBJ references.
- Arms: full source, current-source ManyMesh, preserve-border QEM, and
  meshoptimizer `LockBorder`.
- Shading: compute each vertex normal by summing oriented unnormalized face
  cross-products over incident faces, then normalize. Apply the same fixed
  diffuse light and ambient term as the flat-normal renderer. Do not import or
  transfer authored OBJ normal indices; this diagnostic isolates geometric
  smoothing and is not a PBR/material reproduction.
- Views and rasterization: same 12 orthographic view bases, 256x256 output,
  2x2 box samples, background, transfer function, and light direction as the
  existing screen.
- Metrics: PSNR, SSIM, official LDR-FLIP, silhouette XOR, and coverage MAE.
  Aggregate views within each asset; report paired asset-level deltas and
  95% percentile bootstrap intervals over 14 assets (10,000 draws, seed
  `20261216`).
- Primary comparison: current-source ManyMesh minus exact-face
  meshoptimizer. The diagnostic does not retune thresholds or use quality to
  exclude assets.
- Decision: if the direction of the primary quality difference changes, keep
  both shading assumptions visible in future geometry studies and inspect
  authored-normal preservation before choosing a single shader. If it does
  not change, the flat-normal screen's negative result is not explained by
  this smooth-shading sensitivity. Neither outcome establishes a new method,
  held-out generalization, GPU performance, or human preference.

## Execution and provenance

Run the scorer in the prescribed `ManyMesh-Ubuntu-D` WSL2 distro using the
existing `/root/ManyMesh-build/projective-rgb-venv` environment. Preserve raw
per-view data and rendered images under ignored `out/`; this file records only
the predeclared comparison and result.

Reproduction command from `E:\ManyMesh`:

```powershell
wsl -d ManyMesh-Ubuntu-D -u root --exec /root/ManyMesh-build/projective-rgb-venv/bin/python `
  /mnt/e/ManyMesh/tools/mmtrain/score_smooth_normal_robustness.py `
  --screen-report /mnt/e/ManyMesh/out/current-source-actual-face-20261216/report.json `
  --asset-screen /mnt/e/ManyMesh/tools/mmtrain/polyhaven_fresh_asset_matched_face_screen_20261125.json `
  --out /mnt/e/ManyMesh/out/smooth-normal-robustness-20261216
```

The scorer verified the frozen input-screen hash, each source hash, each
normalized reference OBJ hash, and each of the three geometry archive hashes
before rendering. An independent report audit confirmed 14 assets, 12 views
per candidate per asset, 3,024 finite per-view metric values, and 672 saved
PNGs. No values were missing or non-finite.

## Results

Delta is current-source ManyMesh minus the control. Positive PSNR/SSIM and
negative FLIP/silhouette/coverage deltas favor ManyMesh.

| Control | PSNR dB (95% asset-bootstrap CI) | SSIM | LDR-FLIP | Silhouette XOR | Coverage MAE | Assets where current wins all four primary metrics |
|---|---:|---:|---:|---:|---:|---:|
| Preserve-border QEM | -6.581 `[-8.163, -4.806]` | -0.01057 `[-0.01574, -0.00585]` | +0.007417 `[+0.003864, +0.011422]` | +0.000718 `[+0.000009, +0.001259]` | +0.000685 `[-0.000005, +0.001218]` | 1/14 |
| meshoptimizer `LockBorder` | -6.860 `[-8.365, -5.401]` | -0.01233 `[-0.01721, -0.00785]` | +0.008657 `[+0.005188, +0.012469]` | +0.001037 `[+0.000710, +0.001375]` | +0.001038 `[+0.000708, +0.001376]` | 0/14 |

Against meshoptimizer, ManyMesh is worse on PSNR, SSIM, LDR-FLIP, and
silhouette XOR on all 14 assets; every paired asset-bootstrap interval is
unfavorable. Against QEM, the aggregate deltas are also unfavorable on all
four metrics; 13/14 assets are worse on each metric, and one asset wins all
four. Therefore, recomputing smooth vertex
normals does not reverse or explain the earlier flat-normal ranking. This
supports continuing to treat current ManyMesh quality as a real development
failure, rather than dismissing it as a flat-shading artifact.

This is still a software-rasterized, grayscale geometric diagnostic. The
normals were recomputed from each candidate, not transferred from authored OBJ
normal indices; textures, PBR, actual Filament output, hardware GPU time,
mobile performance, temporal behavior, and human preference remain unmeasured.
The assets were already exposed during development, so this is not held-out
confirmation and it does not advance a new algorithm.

Raw result: ignored `out/smooth-normal-robustness-20261216/report.json`,
SHA-256 `c4a2c3b588d9da52581a363ea2b91ff96a1e6c8025021b482e6e3618091d54cf`.
Scorer SHA-256 `3825d54f2418671b74e0a20abc4ec52876f78724e8d9c7742ca7d246aadfbe75`.
The run took 75.8 seconds in the WSL CPU environment; this is not a GPU
performance measurement.
