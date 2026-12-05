# Scale/sensitivity mixed-LOD policy screen (2026-12-05)

## Decision

The post-hoc exclusion from the exploratory screen can be replaced by a frozen
calibration rule. An isolated source-versus-cluster2 prepass on four calibration
assets measured their maximum mean LDR-FLIP as `0.000110999`. With a fixed 10%
margin, the retention threshold is `0.000122099`; applying it to four held-out
assets retains source only for `StainedGlassLamp` (`0.000141662`).

Using that generated policy, the dense 200-instance mixed-scale scene passed the
**local development** quality-and-cost screen in two long repeats: GPU p50 was
5.36% and 8.18% lower than source, while mean PSNR changed by −0.008298 dB and
mean LDR-FLIP by +0.0000501. This is not yet a SIGGRAPH or generalization pass:
the assets are still a reused development pool, the prepass uses isolated
instances and fixed views, and no independent 20-asset confirmation set has
been scored.

The active line is now a measurable two-stage controller: derive an asset
sensitivity floor on calibration assets, then combine it with a screen-scale
budget for the scene cut. The next gate is to freeze the same procedure on a
new licensed asset split and include complete selection/upload/frame cost.

## Frozen calibration and policy

| Split | Assets |
|---|---|
| Calibration | `AntiqueCamera`, `GlassVaseFlowers`, `IridescenceLamp`, `Lantern` |
| Held out within development pool | `SheenChair`, `SheenCloth`, `StainedGlassLamp`, `ToyCar` |

The prepass renders one isolated instance per asset at scale `0.48` from the
three mixed-scale eyes. The policy script computes

`threshold = max(calibration mean LDR-FLIP) * (1 + 0.10)`

and retains source when held-out sensitivity exceeds that threshold. The
generated policy has `StainedGlassLamp` as the only source-retained asset; the
other three held-out assets are eligible for cluster2 at scale `<= 0.48`.

## Long-repeat scene result

The scene contains 200 instances on the deterministic 18x13 grid, uses 15
indexed draws for the policy versus 8 source draws, and renders at 1280x720 with
4x MSAA. Hardware is Intel Iris Xe/D3D12 driver `31.0.101.4502`; each repeat
uses three fixed eyes, 48 frames, and five timing batches.

| Repeat | Source p50 (ms) | Policy p50 (ms) | GPU delta | PSNR delta | SSIM delta | FLIP delta | Silhouette delta |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 11.614314 | 10.991345 | −5.364% | −0.008298 dB | −0.0000446 | +0.0000501 | +0.0000213 |
| B | 11.652821 | 10.699618 | −8.180% | −0.008298 dB | −0.0000446 | +0.0000501 | +0.0000213 |

The two timing rows are paired repeats, not a confidence interval over assets.
The image metrics are aggregated over the three fixed eyes; no human study,
LPIPS, phone timing, power, or complete presentation cost is claimed.

## Reproduction

```powershell
python tools/mmtrain/probe_asset_lod_sensitivity.py `
  --manifest out/geometry-refinement-pilot/motion-96.json `
  --meshes out/geometry-refinement-pilot/motion-meshes `
  --stock out/mixed-scene/stock --shader-root out/deps/bevy-smaa `
  --out out/asset-lod-sensitivity-20261205.json --scale 0.48 --frames 4 --batches 1

python tools/mmtrain/derive_sensitivity_policy.py `
  out/asset-lod-sensitivity-20261205.json `
  --calibration-assets AntiqueCamera GlassVaseFlowers IridescenceLamp Lantern `
  --heldout-assets SheenChair SheenCloth StainedGlassLamp ToyCar `
  --margin 0.10 --out out/asset-lod-sensitivity-policy-20261205.json

python tools/mmtrain/bench_scale_quality_floor_mix.py `
  --manifest out/geometry-refinement-pilot/motion-96.json `
  --meshes out/geometry-refinement-pilot/motion-meshes `
  --stock out/mixed-scene/stock --shader-root out/deps/bevy-smaa `
  --out out/scale-quality-floor-mix-dense200-policy-long-a-20261205.json `
  --frames 48 --batches 5 --dense-count 200 --thresholds 0.48 `
  --sensitivity-policy out/asset-lod-sensitivity-policy-20261205.json
```

Repeat B uses the same command with output suffix `long-b`.

| Artifact | SHA-256 |
|---|---|
| Sensitivity prepass | `f91ee99e65e2a49a618f40f2372ffdecbb9b912d4cdc40a3eebb3064133af9fb` |
| Derived policy | `2f778b9c777df6b3d8b0d5995e4d2a4c295e3ea0642f3887582b03aa029d70a5` |
| Policy screen A | `1715905bb5b42a61dabe6241d08f008edc961f2645b4a5aa761efa321b102604` |
| Policy screen B | `6b33d0b4aebc48e8e0b7b9434c4897106f9e78669b192f67f72e23628099cdbd` |

Raw receipts remain under ignored `out/` paths. The source scripts and this
decision record are the reviewed artifacts.
