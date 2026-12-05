# Scale/sensitivity policy transfer screen: display-wall (2026-12-05)

## Decision

The calibration-derived rule does not transfer automatically. The default
rule, `max(calibration mean LDR-FLIP) * 1.10`, retained no source asset on the
display-wall split and failed the quality floor in the short screen: it was
5.74% faster, but lost 0.070317 dB PSNR and added 0.0003726 LDR-FLIP.

An absolute, predeclared quality floor of mean LDR-FLIP `0.000100` retained
`Avocado`, `FlightHelmet`, and `GlassVaseFlowers` at source. It recovered the
image metrics in the short screen, but the two long repeats straddled the 5%
cost margin (`-4.7552%` and `-5.4837%` GPU p50). This is therefore **not a
passed transfer gate**. It is a useful calibration result and a warning that
the threshold must be frozen before looking at the held-out outcome; no
threshold sweep is promoted as a result.

The active line remains one quality-constrained, cost-aware cut controller.
The next gate is a new licensed asset split, with the threshold declared in
advance, complete selection/upload/presentation cost, and enough repeats to
separate a 5% effect from timing noise. No mobile or SIGGRAPH claim follows
from this screen.

## Protocol

The display-wall scene uses the same renderer and source/cluster2 comparison
as the mixed-scale development screen: 200 deterministic instances, 1280x720,
4x MSAA, three fixed eyes, 48 frames, five timing batches, Intel Iris Xe / D3D12
driver `31.0.101.4502`. The isolated sensitivity prepass uses scale `0.48` and
four calibration assets (`AntiqueCamera`, `Avocado`, `FlightHelmet`,
`GlassVaseFlowers`), with `SheenCloth`, `ToyCar`, and `WaterBottle` held out.

The absolute threshold is a declared control, not a post-hoc selected winner:
it was chosen before reading the dense-scene receipt because the default
calibration rule produced no retained asset. The short result is included only
to expose the long-repeat stability requirement.

## Long-repeat absolute-floor result

| Repeat | Source p50 (ms) | Policy p50 (ms) | GPU delta | PSNR delta | SSIM delta | FLIP delta | Silhouette delta |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 13.510165 | 12.867734 | -4.7552% | -0.006788 dB | -0.00003174 | +0.00004763 | +0.00001338 |
| B | 12.764435 | 12.064470 | -5.4837% | -0.006788 dB | -0.00003174 | +0.00004763 | +0.00001338 |

Both repeats stayed inside the declared image margins, but only one reached
the 5% cost margin. The result is inconclusive and remains development-only.

## Reproduction

```powershell
python tools/mmtrain/probe_asset_lod_sensitivity.py `
  --scene display-wall `
  --manifest out/geometry-refinement-pilot/motion-96.json `
  --meshes out/geometry-refinement-pilot/motion-meshes `
  --stock out/mixed-scene/stock --shader-root out/deps/bevy-smaa `
  --out out/asset-lod-sensitivity-display-wall-20261205.json `
  --scale 0.48 --frames 4 --batches 1

python tools/mmtrain/derive_sensitivity_policy.py `
  out/asset-lod-sensitivity-display-wall-20261205.json `
  --calibration-assets AntiqueCamera Avocado FlightHelmet GlassVaseFlowers `
  --heldout-assets SheenCloth ToyCar WaterBottle `
  --absolute-threshold 0.000100 `
  --out out/asset-lod-sensitivity-display-wall-absolute-policy-20261205.json

python tools/mmtrain/bench_scale_quality_floor_mix.py `
  --scene display-wall `
  --manifest out/geometry-refinement-pilot/motion-96.json `
  --meshes out/geometry-refinement-pilot/motion-meshes `
  --stock out/mixed-scene/stock --shader-root out/deps/bevy-smaa `
  --out out/scale-quality-floor-display-wall-absolute-long-a-20261205.json `
  --frames 48 --batches 5 --dense-count 200 --thresholds 0.48 `
  --sensitivity-policy out/asset-lod-sensitivity-display-wall-absolute-policy-20261205.json
```

Repeat B uses the same command with output suffix `long-b`; the short command
uses 16 frames and two batches.

| Artifact | SHA-256 |
|---|---|
| Sensitivity prepass | `1969fe0b9ab34fea6c07761ecb70ef1e0a4e48329287fe2034d655fe88fe0a6c` |
| Default derived policy | `fff1b0629f2e1aba347ce60ab3bbecbed8dd964b274b9a9bd69f31858ecff4a3` |
| Absolute-floor policy | `06265f4fb670f2b63c7b48551f223c1a9e45022104de662caa1b9dcf4bcbe389` |
| Short screen | `525aa1f5b33334d778ff79a7c572de3822142659f6dd1fb0472c0b0fc97cdb9d` |
| Long screen A | `c879ccc2df22b1abf7c09d9fc084f2c310e30053105f3c6a9601c4912578b439` |
| Long screen B | `e54a8217e1f84e52c395ac9b493014e7c4c1b5ff57fb5be90104f9d51314b767` |

Raw receipts remain under ignored `out/` paths. The source scripts and this
decision record are the reviewed artifacts.
