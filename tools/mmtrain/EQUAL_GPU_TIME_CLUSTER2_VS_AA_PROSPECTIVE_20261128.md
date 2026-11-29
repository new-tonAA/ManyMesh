# Prospective equal-GPU-time cluster LOD versus reconstruction screen

Status: **frozen development screen; no image capture has been scored yet**.
This is a prospective local re-capture using reconstructed source geometry,
not an exact replay of the missing 2026-11-27 export pipeline and not a paper
claim.

## Question and stop decision

On the local Intel Iris Xe/D3D12 desktop, does a stock cluster2 cut rendered
with 4x MSAA provide better image quality than a full-source image-reconstruction
arm at the same measured GPU pass time? A miss closes this configuration as a
desktop lead. A pass only justifies a separately frozen, asset-held-out study;
it does not establish a new algorithm, mobile benefit, or SIGGRAPH contribution.

## Frozen inputs and eligible cohort

- Source receipt: `out/mixed-scene/baseline-720p.json`, SHA-256
  `74625e69980a9c7749b361d64a2892aa8dbffacbc216401065fb64d359f834c2`.
- Stock cut receipt: `out/mixed-scene/stock/cluster-cuts.json`, SHA-256
  `f54ed747e3265b44dc5df4f78ad7b87dd5998839e1752499edca3d5daf584788`.
- Use the exact 13 pinned Khronos OBJ source inputs and their CC0-1.0
  provenance from the source receipt. Reconstruct the source reference from
  each OBJ in this run. Do not use the old screenshots or claim exact replay:
  reconstructed PLY byte hashes matched 0/13 in the recovery preflight.
- Before rendering, include an asset for the cluster2 arm only if its source
  OBJ vertex/face counts and pinned cluster index hash/shape/range checks pass,
  its repeated-index, duplicate, degenerate, and nonmanifold counts do not
  increase over source, and its boundary-edge count does not increase over
  source. This is a whole-mesh simplification comparison: exact preservation of
  every source boundary edge is not required. Boundary movement is exposed to
  silhouette and image metrics. The frozen input preflight selects nine assets;
  do not remove or add assets based on their rendered scores.
- These are reused development assets. The result cannot be called held-out or
  independently licensed confirmation evidence.
- Frozen cluster2 cohort from the no-image preflight: `Avocado`,
  `BarramundiFish`, `GlassVaseFlowers`, `IridescenceLamp`, `Lantern`,
  `SheenChair`, `SheenCloth`, `ToyCar`, and `WaterBottle`.

## Capture conditions

- Capture all three fixed layouts (`display-wall`, `layered-aisles`,
  `mixed-scale`) and all three fixed views per layout from
  `bench_mixed_scenes.py`.
- Use the existing 1280x720 offscreen D3D12 renderer, flat grayscale shader,
  and 2x 4-sample MSAA full-source reference resolved to 1280x720. Keep camera,
  transforms, shader, metric code, and transfer function identical across arms.
- For each mode/view, run three batches of 24 timestamped GPU frames after the
  existing precondition passes. Preserve all 72 measurements; compare p50 GPU
  pass time and report p95. This is not full application frame time: CPU
  selection/submission, presentation, loading, power, and mobile hardware are
  outside scope.
- Record source native, source 4x MSAA, source SMAA, source half-resolution
  linear and cubic reconstruction, QEM+4x MSAA, whole-mesh meshoptimizer+4x
  MSAA, cluster1+4x MSAA, and cluster2+4x MSAA. The primary claim is only
  cluster2 versus source-only reconstruction arms. QEM and meshoptimizer remain
  visible controls; an arm that fails the same topology screen is ineligible
  for a quality win and must be labeled.

## Metrics, matching, and decision rule

Report PSNR (dB), SSIM, LDR-FLIP, and silhouette XOR for every scene/view/mode,
plus each arm's p50 and p95 GPU pass time. A geometry/source pair is time-
matched only when the ratio of p50 GPU times lies in `[1/1.05, 1.05]` for the
same scene and view. Keep every pair in that band. For the decision row, select
the best matched source-only arm by lower FLIP, then higher PSNR, then higher
SSIM; never select an arm outside the time band.

Call a pair a provisional all-metric pass only when cluster2-minus-source has
PSNR at least `-0.10 dB`, SSIM at least `-0.001`, and FLIP at most `-0.0001`.
Advance cluster2 only if at least two of three views pass in at least two of
the three layouts, and no layout with at least two matched views has median
FLIP regression greater than `+0.0001`. Otherwise close this exact configuration.
Report missing time matches and all failures; do not interpolate.

Views and layouts reuse the same nine-asset development cohort and are not
independent samples. Do not report asset-bootstrap confidence intervals from
these observations or treat the scene-view gate as confirmation. The follow-up
must use a separately licensed, category-balanced set, preserve per-asset
results, and compare against QEM and meshoptimizer at matched geometry and
matched complete-frame time before any paper claim.

## Reproduction

The input-only preflight is run first and does not create a GPU context:

```powershell
$env:PYTHONPATH = (Resolve-Path 'out/manymesh-research-pydeps-20261123').Path
python -m py_compile tools/mmtrain/bench_equal_budget_reconstructed_inputs.py
python tools/mmtrain/bench_equal_budget_reconstructed_inputs.py `
  --time-screen --prepare-only `
  --out out/equal-gpu-reconstructed-20261128/time-screen-preflight.json
```

Only after that preflight matches the frozen nine-asset cohort, run the full
capture with the same dependency path:

```powershell
python tools/mmtrain/bench_equal_budget_reconstructed_inputs.py `
  --time-screen `
  --out out/equal-gpu-reconstructed-20261128/time-screen-result.json `
  --captures out/equal-gpu-reconstructed-20261128/time-screen-captures
```

Hash the script, receipts, and raw result. A quality-score or timing change
after the first capture requires a new protocol and a new result path.
