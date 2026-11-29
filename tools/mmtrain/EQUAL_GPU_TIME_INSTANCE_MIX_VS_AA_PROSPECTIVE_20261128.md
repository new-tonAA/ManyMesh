# Prospective per-instance LOD mix versus image reconstruction

Status: **frozen development screen; quality capture has not started**. This
follows the fixed-cluster2 budget miss by testing intermediate geometry
budgets. The LOD allocator is a conventional deterministic control, not a
novelty claim.

## Question

Can a fixed fraction of instances use the stock cluster1 cut while the rest
retain source geometry, so cluster1+4x-MSAA falls within 5% GPU pass time of a
full-source native, MSAA, SMAA, or half-resolution reconstruction arm? If it
does, does the candidate pass PSNR, SSIM, and LDR-FLIP margins against the best
time-matched source-only arm? A budget miss produces no equal-time quality
conclusion. A quality pass advances only to an asset-held-out screen.

## Frozen inputs and eligible cohort

- Use the same receipts as the preceding local screen:
  `out/mixed-scene/baseline-720p.json`, SHA-256
  `74625e69980a9c7749b361d64a2892aa8dbffacbc216401065fb64d359f834c2`, and
  `out/mixed-scene/stock/cluster-cuts.json`, SHA-256
  `f54ed747e3265b44dc5df4f78ad7b87dd5998839e1752499edca3d5daf584788`.
- Use the nine pre-existing cluster2-screen assets: `Avocado`,
  `BarramundiFish`, `GlassVaseFlowers`, `IridescenceLamp`, `Lantern`,
  `SheenChair`, `SheenCloth`, `ToyCar`, and `WaterBottle`. Before rendering,
  verify source counts and pinned cluster-index hashes. The cluster1 cut must
  not increase repeated-index, duplicate, degenerate, nonmanifold, or boundary
  edge counts relative to its source. The input-only preflight records all
  per-asset topology counts and the selected instance IDs.
- These are reused development assets and overlapping layouts, not held-out
  confirmation data. Source geometry is reconstructed from the pinned OBJ
  inputs; do not claim byte-identical replay of the historical PLY exports.

## Intermediate geometry budgets

For each scene, enumerate every source instance. Estimate its face saving as
`source faces - cluster1 faces`. Sort by descending saving, then asset name,
then the stable index in `scene_instances`. For each of three fixed targets
(10%, 20%, and 30% of total source faces removed), assign instances in that
order to cluster1 until the cumulative estimated saving reaches or exceeds the
target. Keep all other instances at source detail. Do not use camera coverage,
image quality, GPU timing, or a manual asset choice to select the instances.
The preflight freezes the exact selections and achieved face reductions before
any image capture.

This is a deterministic whole-instance LOD mix. Selection is fixed across all
three views of a scene. The screen measures the GPU cost of the extra draw
groups; it does not measure CPU-side selection overhead.

## Capture and metrics

- Capture the three fixed layouts and all three camera views per layout at
  1280x720 on Intel Iris Xe/D3D12. Use the same flat grayscale shader, pinned
  transforms, and 2x 4x-MSAA full-source reference resolved to 1280x720.
- Record the five source-only controls: native, 4x MSAA, SMAA, half-resolution
  linear reconstruction, and half-resolution cubic reconstruction. Also keep
  QEM, whole-mesh meshoptimizer, uniform cluster1, and uniform cluster2 at 4x
  MSAA as diagnostic arms. The primary candidates are only the three instance
  mixes at 4x MSAA. A diagnostic arm that fails its own per-asset topology
  screen remains visible but cannot earn a quality win.
- For every mode and view, keep three batches of 24 GPU-timestamped frames,
  after the existing precondition passes. Report the full 72 timings, median,
  and p95. CPU selection, loading, presentation, power, and mobile hardware are
  outside scope.
- Report PSNR, SSIM, LDR-FLIP, and silhouette XOR against the same full-source
  reference for every scene/view/mode. Do not promote unmatched quality scores
  into the equal-time decision.

A geometry/source pair is time-matched when the ratio of their per-view GPU
p50 values is within `[1/1.05, 1.05]`. Preserve every matched pair. For each
mix/view, choose the best matched source-only arm by lower FLIP, then higher
PSNR, then higher SSIM. A provisional all-metric pass requires candidate-minus-
source PSNR at least `-0.10 dB`, SSIM at least `-0.001`, and FLIP at most
`-0.0001`. A mix advances only if at least two of three views pass in at least
two layouts and no layout with two or more matches has median FLIP regression
above `+0.0001`. Otherwise close that budget. If no time match exists, record
budget mismatch and make no quality claim.

The nine scene views reuse the same models and are not independent samples.
Do not report asset-bootstrap confidence intervals or claim generalization.
Even a pass is only a desktop development result and does not establish
perceptual preference or SIGGRAPH novelty.

## Reproduction

Run the geometry-only selection preflight first:

```powershell
$env:PYTHONPATH = (Resolve-Path 'out/manymesh-research-pydeps-20261123').Path
python -m py_compile tools/mmtrain/bench_equal_budget_reconstructed_inputs.py
python tools/mmtrain/bench_equal_budget_reconstructed_inputs.py `
  --instance-mix-screen --prepare-only `
  --out out/equal-gpu-reconstructed-20261128/instance-mix-preflight.json
```

If the preflight reports the nine frozen assets in every scene, capture all
three budgets with the exact selections it records:

```powershell
python tools/mmtrain/bench_equal_budget_reconstructed_inputs.py `
  --instance-mix-screen `
  --out out/equal-gpu-reconstructed-20261128/instance-mix-result.json `
  --captures out/equal-gpu-reconstructed-20261128/instance-mix-captures
```

Preserve the previous cluster2 result. Any changes to the candidate selection,
rendering, metrics, or margins require a new protocol and result path.
